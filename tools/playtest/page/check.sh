#!/bin/bash
# Check the players' page in a real browser. check.sh <dm20-protocol checkout with a .venv>
# Needs node with playwright. Uses ports 8101 and 8102. Prints ok/FAIL lines; leaves screenshots in the folder it names.
set -e
here=$(cd "$(dirname "$0")" && pwd); py="$(cd "$1" && pwd)/.venv/bin/python"; w=$(mktemp -d); cd "$w"
trap 'kill $p1 $p2 2>/dev/null' EXIT
"$py" "$here/demo.py" 8101 combat >8101.txt 2>8101.err & p1=$!
"$py" "$here/demo.py" 8102 calm >8102.txt 2>8102.err & p2=$!
for i in $(seq 100); do [ -s 8101.txt ] && [ -s 8102.txt ] && break; sleep .2; done
tok() { python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["a"])' "$1"; }
node "$here/shot.js" 8101 "$(tok 8101.txt)" dark dark & s1=$!
node "$here/shot.js" 8102 "$(tok 8102.txt)" light light & s2=$!
wait $s1; wait $s2
node "$here/e2e.js" | tee result.txt
echo "screenshots: $w"
! grep -q '^FAIL' result.txt
