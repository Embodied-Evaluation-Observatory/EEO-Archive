#!/usr/bin/env bash
# 把 2026-12-07（仅存档页）与 2026-12-14（正式快照）发布到 EEO-Archive 站点。
# 用法：bash publish_snapshot_site.sh <站点仓库目录> [--dry-run]
# 只增不删：不删仓库里任何文件，index.html 只替换 "Public evaluation snapshot" 那一段。
set -euo pipefail

REPO="${1:-/workspace/具身智能决策判定能力研究主线/GitHub and Web上传文件/EEO-archive}"
DRY=0
[ "${2:-}" = "--dry-run" ] && DRY=1
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

die(){ echo "错误：$*" >&2; exit 1; }

[ -d "$REPO/.git" ] || die "不是 git 仓库：$REPO"
case "$(git -C "$REPO" remote get-url origin)" in
  *EEO-Archive*) ;;
  *) die "远端不像 EEO-Archive：$(git -C "$REPO" remote get-url origin)" ;;
esac

for f in archive_only_2026-12-07.html archive_only_2026-12-07.zh.html snapshot_2026-12-07.csv \
         public_eval_snapshot_2026-12-14.html public_eval_snapshot_2026-12-14.zh.html snapshot_2026-12-14.csv; do
  [ -f "$SRC/$f" ] || die "缺文件：$SRC/$f"
done

echo "== 1/5 拉远端"
git -C "$REPO" switch main
git -C "$REPO" pull --ff-only

echo "== 2/5 拷贝页面"
for d in 2026-12-07 2026-12-14; do
  mkdir -p "$REPO/public-eval/$d"
done
cp "$SRC"/archive_only_2026-12-07.html "$SRC"/archive_only_2026-12-07.zh.html \
   "$SRC"/snapshot_2026-12-07.csv            "$REPO/public-eval/2026-12-07/"
cp "$SRC"/public_eval_snapshot_2026-12-14.html "$SRC"/public_eval_snapshot_2026-12-14.zh.html \
   "$SRC"/snapshot_2026-12-14.csv            "$REPO/public-eval/2026-12-14/"

echo "== 3/5 改写 index.html 的快照段"
python3 - "$REPO/index.html" <<'PY'
import re, sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
block = '''<h2>Public evaluation snapshot</h2>
  <p><a href="public-eval/2026-12-14/public_eval_snapshot_2026-12-14.html">2026-12-14 snapshot</a>
  · <a href="public-eval/2026-12-14/public_eval_snapshot_2026-12-14.zh.html">中文</a>
  · <a href="public-eval/2026-12-14/snapshot_2026-12-14.csv">CSV</a>
  — biweekly public-run readout, English primary with a Chinese companion.
  This is a site page, not a frozen archive release, and it carries no DOI. <br><a href="public-eval/2026-11-30/datacenterbench.html">DatacenterBench board</a> — standalone board, not pooled into the snapshot.</p>
  <p><a href="public-eval/2026-12-07/archive_only_2026-12-07.html">2026-12-07</a>
  · <a href="public-eval/2026-12-07/archive_only_2026-12-07.zh.html">中文</a>
  — archive only, kept so the change column of the next snapshot has a reachable baseline.</p>'''
i = s.find('<h2>Public evaluation snapshot</h2>')
if i < 0:
    sys.exit('找不到 "Public evaluation snapshot" 段，index.html 结构变了，停手')
j = s.find('</p>', i)
if 'public-eval/2026-12-14' in s[i:j]:
    print('index.html 已指向 2026-12-14，跳过改写')
else:
    s = s[:i] + block + s[j+4:]
    open(p, 'w', encoding='utf-8').write(s)
    print('index.html 已更新')
PY

echo "== 4/5 变更预览"
git -C "$REPO" add -A public-eval index.html
git -C "$REPO" status --short
git -C "$REPO" diff --cached --stat

if [ "$DRY" = "1" ]; then
  echo "== dry-run，停在提交之前（提交：git -C \"$REPO\" reset 可撤销暂存）"
  exit 0
fi

echo "== 5/5 提交并推送"
git -C "$REPO" commit -m "site: publish public evaluation snapshot 2026-12-14 (en + zh) and the 2026-12-07 archive page"
git -C "$REPO" push origin main

echo "== 验证（Pages 大约一分钟生效）"
for u in \
  public-eval/2026-12-14/public_eval_snapshot_2026-12-14.html \
  public-eval/2026-12-14/public_eval_snapshot_2026-12-14.zh.html \
  public-eval/2026-12-07/archive_only_2026-12-07.html; do
  printf '%s  %s\n' "$(curl -s -o /dev/null -w '%{http_code}' -L --max-time 30 \
    "https://embodied-evaluation-observatory.github.io/EEO-Archive/$u")" "$u"
done

