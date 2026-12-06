#!/usr/bin/env python3
"""Produce a reproduction receipt for one release.

Runs the reader-side verification, hashes the tables it used, and writes a JSON receipt
that a third party can attach to an issue or cite in a paper. The receipt is evidence of
an arithmetic check, not of measurement validity.

Scopes:
  arithmetic  L1: recompute the published summary from the published tables.
  export      L1 + L2 + L3: rebuild the public tables from the redistributed snapshot
              in a temporary clean root, then compare every published file byte for byte.

  python3 tools/reproduce.py --release 2026-11-30
  python3 tools/reproduce.py --release 2026-11-30 --input releases/2026-11-30/robocurve_allruns.json
  python3 tools/reproduce.py --release 2026-11-30 --scope export \
      --input releases/2026-11-30/robocurve_allruns.json --name "A. Reviewer" --org "Uni X"

Exit code: 0 pass, 1 fail, 2 cannot run.
"""

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL_VERSION = '2026-12-04'
PARTNER_HEADER = ('organisation', 'role', 'release_scope', 'access_route',
                  'scope_of_check', 'agreed_on', 'public_note', 'evidence_link')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def git_head():
    try:
        return subprocess.run(['git', '-C', ROOT, 'rev-parse', 'HEAD'], capture_output=True,
                              text=True, timeout=10).stdout.strip()
    except Exception:
        return ''


def tail(text, n=8):
    return text.strip().splitlines()[-n:]


def compare_public(published, generated):
    """Byte-compare every file in the published public release directory."""
    names = sorted(n for n in os.listdir(published)
                   if os.path.isfile(os.path.join(published, n)))
    matched, missing, mismatches = [], [], []
    for name in names:
        p = os.path.join(published, name)
        g = os.path.join(generated, name)
        if not os.path.isfile(g):
            missing.append(name)
        elif sha256(p) != sha256(g):
            mismatches.append(name)
        else:
            matched.append(name)
    extra = sorted(n for n in os.listdir(generated)
                   if os.path.isfile(os.path.join(generated, n)) and n not in names)
    return {
        'files_compared': len(names),
        'matched': matched,
        'missing': missing,
        'mismatches': mismatches,
        'extra': extra,
        'pass': not missing and not mismatches and not extra,
    }


def run_export(release, keep=False):
    """Re-export a frozen release in a temporary clean root and compare the result."""
    tmp = tempfile.mkdtemp(prefix='eeo-export-')
    try:
        for item in ('tools', 'releases'):
            shutil.copytree(os.path.join(ROOT, item), os.path.join(tmp, item))
        proto = os.path.join(ROOT, 'reda-protocol.md')
        if os.path.isfile(proto):
            shutil.copy2(proto, os.path.join(tmp, 'reda-protocol.md'))

        cmd = [sys.executable, os.path.join(tmp, 'tools', 'export_public.py'),
               '--release', release, '--root', tmp, '--no-parquet']
        proc = subprocess.run(cmd, capture_output=True, text=True)
        generated = os.path.join(tmp, 'public', release)
        published = os.path.join(ROOT, 'public', release)
        comparison = compare_public(published, generated) if os.path.isdir(generated) else {
            'files_compared': len(os.listdir(published)),
            'matched': [], 'missing': sorted(os.listdir(published)),
            'mismatches': [], 'extra': [], 'pass': False,
        }
        result = {
            'command': 'python3 tools/export_public.py --release %s --root <temporary-clean-root> --no-parquet' % release,
            'exit_code': proc.returncode,
            'output_tail': tail(proc.stdout + proc.stderr),
            'comparison': comparison,
            'generated_checksums_sha256': sha256(os.path.join(generated, 'checksums.txt'))
            if os.path.isfile(os.path.join(generated, 'checksums.txt')) else '',
            'published_checksums_sha256': sha256(os.path.join(published, 'checksums.txt'))
            if os.path.isfile(os.path.join(published, 'checksums.txt')) else '',
            'pass': proc.returncode == 0 and comparison['pass'],
        }
        if keep:
            result['kept_root'] = tmp
        return result
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--release', required=True)
    ap.add_argument('--input', default='', help='copy of the sealed snapshot, if held')
    ap.add_argument('--out', default='')
    ap.add_argument('--name', default='')
    ap.add_argument('--org', default='')
    ap.add_argument('--scope', default='arithmetic',
                    choices=['arithmetic', 'export', 'deposit'])
    ap.add_argument('--keep-export', action='store_true',
                    help='keep the temporary clean root for inspection')
    ap.add_argument('--no-consent', action='store_true')
    a = ap.parse_args()

    pub = os.path.join(ROOT, 'public', a.release)
    if not os.path.isdir(pub):
        sys.exit('MISSING: public/%s' % a.release)

    cmd = [sys.executable, os.path.join(ROOT, 'tools', 'verify_public.py'), '--release', a.release]
    if a.input:
        cmd += ['--input', a.input]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    l1_ok = proc.returncode == 0

    receipt = {
        'tool': 'tools/reproduce.py',
        'tool_version': TOOL_VERSION,
        'release': a.release,
        'scope': a.scope,
        'checked_at_utc': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
        'repository_commit': git_head(),
        'environment': {'python': platform.python_version(), 'platform': platform.platform()},
        'inputs': {},
        'l1': {
            'command': 'python3 tools/verify_public.py --release %s%s'
                       % (a.release, (' --input %s' % a.input) if a.input else ''),
            'exit_code': proc.returncode,
            'output_tail': tail(proc.stdout + proc.stderr),
            'pass': l1_ok,
        },
        'not_checked': ['source record completeness',
                        'measurement validity of the benchmark',
                        'whether attempts.csv reflects every original evaluation'],
    }

    for name in ('attempts.csv', 'cells.csv', 'release_summary.csv'):
        p = os.path.join(pub, name)
        if os.path.isfile(p):
            receipt['inputs'][name] = sha256(p)
    if a.input and os.path.isfile(a.input):
        receipt['inputs']['snapshot'] = {'file': os.path.basename(a.input),
                                         'sha256': sha256(a.input)}

    export_result = None
    if a.scope == 'export':
        export_result = run_export(a.release, keep=a.keep_export)
        receipt['export'] = export_result

    if a.scope == 'export':
        verdict = 'pass' if (l1_ok and export_result and export_result['pass']) else 'fail'
    else:
        verdict = 'pass' if l1_ok else 'fail'
    receipt['result'] = verdict

    if a.name:
        receipt['reproducer'] = {'name': a.name, 'organisation': a.org,
                                 'consent_to_be_named': not a.no_consent}

    out = a.out or os.path.join(ROOT, 'receipts', '%s-%s.json'
                                % (a.release, receipt['checked_at_utc'].replace(':', '')))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)

    summary = {'result': verdict, 'receipt': out, 'scope': a.scope}
    if export_result:
        summary['export'] = {
            'files_compared': export_result['comparison']['files_compared'],
            'matched': len(export_result['comparison']['matched']),
            'missing': export_result['comparison']['missing'],
            'mismatches': export_result['comparison']['mismatches'],
            'extra': export_result['comparison']['extra'],
        }
        summary['tail'] = export_result['output_tail']
    else:
        summary['tail'] = receipt['l1']['output_tail']
    print(json.dumps(summary, ensure_ascii=False, indent=1))

    if a.name and not a.no_consent:
        row = {'organisation': a.org or '(not given)', 'role': 'external reproducer',
               'release_scope': a.release,
               'access_route': 'public tables' if a.scope == 'arithmetic'
               else ('redistributed snapshot' if a.scope == 'export' else 'sealed bytes'),
               'scope_of_check': a.scope, 'agreed_on': receipt['checked_at_utc'][:10],
               'public_note': 'receipt %s' % os.path.basename(out),
               'evidence_link': ''}
        print('partner row (append after review):')
        print(','.join(row[k] for k in PARTNER_HEADER))

    return 0 if verdict == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
