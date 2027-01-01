#!/bin/bash
# Start one simulated game in the background. Results: $PLAYTEST_DIR/<name>/
#   run.sh solo  <ref> <name> <opening> <persona> <turns>  [extra play.py flags]
#   run.sh party <ref> <name> <port> <minutes> <posts>     [extra party.py flags]
# <ref> is "work" (the files as they are now) or any git ref, e.g. origin/main, to test an older version.
set -e
[ $# -ge 6 ] || { sed -n 2,6p "$0"; exit 1; }
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd)
dir=${PLAYTEST_DIR:-${TMPDIR:-/tmp}/dnd-playtest}; kind=$1 ref=$2 name=$3 a=$4 b=$5 c=$6; shift 6
out="$dir/$name"; [ ! -e "$out" ] || { echo "$out exists; pick another name"; exit 1; }
mkdir -p "$out"
# a snapshot, so editing the plugin doesn't change a game that is running
if [ "$ref" = work ]; then cp -r "$repo/plugin" "$out/plugin"; else git -C "$repo" archive "$ref" plugin | tar -x -C "$out"; fi
if [ "$kind" = solo ]; then
  nohup python3 "$here/play.py" --plugin "$out/plugin" --out "$out" --opening "$here/openings/$a.txt" --player "$here/personas/$b.txt" --turns "$c" "$@" >"$out/run.log" 2>&1 </dev/null &
else
  p="$here/personas"
  nohup uv run -q --no-project --with websockets python -u "$here/party.py" --plugin "$out/plugin" --out "$out" --port "$a" --minutes "$b" --posts "$c" --opening "$here/openings/party.txt" \
    --players "Teasel Underbough=Sam:$p/sam.txt" "Sister Ione Marsh=Alex:$p/alex.txt" "Brannoch Hale=Jo:$p/jo.txt" "$@" >"$out/run.log" 2>&1 </dev/null &
fi
echo "$out (pid $!)"
