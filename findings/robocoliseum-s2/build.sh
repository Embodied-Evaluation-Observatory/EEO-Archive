#!/usr/bin/env bash
# Rebuild the RoboColiseum Season II readout bundle from fixtures.py and run the
# consistency gate. Deterministic: every number traces to fixtures.py; nothing is
# hand-transcribed.
#
#   bash build.sh            # regenerate readings + dashboard, then check
#
# Run from this directory. The audit index (audits/EXTERNAL_AUDITS.md) is rebuilt
# from findings/*/finding.json by tools/build_audit_index.py at the archive root.
set -euo pipefail
cd "$(dirname "$0")"

python3 readings/robocoliseum-s2/build_readings.py
python3 dashboard_gen.py --write
python3 check_all.py

echo
echo "bundle OK: readings CSV, note table, dashboard DATA and reading.json all trace to fixtures.py"
