#!/usr/bin/env bash
# Blind Sol spot-check (opencode, OpenAI subscription) on manticore.
#   bash recog/solcheck.sh ratings/spotcheck/NAME [checker-name]
# Two stages so the open answers really are blind: stage 1 sees ONLY the PNGs and writes
# open.json; stage 2 then gets families.txt and writes picks. (One combined stage let Sol read
# the list before committing to open answers, iteration 3.) opencode runs with cwd = the temp
# dir, since it auto-rejects writes outside its project dir. Never sees key.json.
# Writes NAME/answers-<checker>.json, then runs spotcheck.py score.
set -eu
dir=$(realpath "$1"); who=${2:-sol}; OC=${OC:-~/.opencode/bin/opencode}; SOL=${SOL:-openai/gpt-5.6-sol}
REPO=$(cd "$(dirname "$0")/.." && pwd); PY=${PY:-$REPO/.venv/bin/python}
tmp=$(mktemp -d); cp "$dir"/*.png "$tmp"/
cd "$tmp"
# opencode sometimes auto-rejects Sol's file write; Sol then retries with a shell command that
# carries the whole JSON, also rejected. salvage takes the last such {"01": ...} object from the log.
salvage() { [ -s "$1" ] || "$PY" -c 'import re,sys,json; m=re.findall(r"\{(?:\\?\"\d\d\\?\": ?\\?\"[^\"\\]*\\?\",? ?)+\}",open(sys.argv[2]).read()); m and json.dump(json.loads(m[-1].replace(chr(92)+chr(34),chr(34))),open(sys.argv[1],"w"))' "$1" "$2" || true; }
timeout 1800 "$OC" run -m "$SOL" "You are a blind judge. This folder has PNG renders of small sculptures made of candy pieces, each meant to depict something. Look at every PNG with your read tool, briefly, as a person glancing would. For each, write in a few words what it depicts, as specifically as you can, or 'nothing recognizable'. Read no other files. Write open.json in this folder as {\"01\": \"...\", \"02\": \"...\", ...} using the PNG file names without .png as keys. Reply done." < /dev/null > "$tmp/sol-open.log" 2>&1 || true
salvage open.json sol-open.log
[ -s open.json ] || { echo "stage 1 wrote no open.json; see $tmp/sol-open.log" >&2; exit 1; }
cp "$dir"/families.txt "$tmp"/families.txt
timeout 1800 "$OC" run -m "$SOL" "This folder has PNG renders of candy sculptures and open.json, a judge's free-text guess of what each depicts. Read families.txt (the list of possible subjects). For each PNG, pick the single best entry from families.txt for what it depicts (look at the PNG again if unsure). Do not change open.json. Write picks.json in this folder as {\"01\": \"<entry>\", ...}. Reply done." < /dev/null > "$tmp/sol-pick.log" 2>&1 || true
salvage picks.json sol-pick.log
[ -s picks.json ] || { echo "stage 2 wrote no picks.json; see $tmp/sol-pick.log" >&2; exit 1; }
"$PY" - "$tmp" "$dir/answers-$who.json" <<'PY'
import json, sys
t, out = sys.argv[1], sys.argv[2]
o, p = json.load(open(f"{t}/open.json")), json.load(open(f"{t}/picks.json"))
json.dump({k: {"open": o[k], "pick": p.get(k, "")} for k in sorted(o)}, open(out, "w"), indent=1)
PY
cd "$REPO" && "$PY" rating/spotcheck.py score "$dir"
