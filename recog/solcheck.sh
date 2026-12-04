#!/usr/bin/env bash
# Blind Sol spot-check (opencode, OpenAI subscription) on manticore.
#   bash recog/solcheck.sh ratings/spotcheck/NAME [checker-name]
# Copies only the PNGs + families.txt to a temp dir (never key.json), has Sol answer
# open-then-pick, writes NAME/answers-<checker>.json, then runs spotcheck.py score.
set -eu
dir=$(realpath "$1"); who=${2:-sol}; OC=${OC:-~/.opencode/bin/opencode}; SOL=${SOL:-openai/gpt-5.6-sol}
tmp=$(mktemp -d); cp "$dir"/*.png "$tmp"/; cp "$dir"/families.txt "$tmp"/hidden-families.txt
timeout 1800 "$OC" run -m "$SOL" "You are a blind judge. Folder $tmp has PNG renders of small sculptures made of candy pieces, each meant to depict something. Look at every PNG with your read tool, briefly, as a person glancing would. Step 1: for each, write in a few words what it depicts with no hints (open), or 'nothing recognizable'. Only after ALL open answers are decided, read $tmp/hidden-families.txt and pick the single best entry for each (pick). Read no other files. Write $tmp/answers.json as {\"01\": {\"open\": \"...\", \"pick\": \"...\"}, ...} using the PNG file names without .png as keys. Reply done." < /dev/null > "$tmp/sol.log" 2>&1 || true
cp "$tmp/answers.json" "$dir/answers-$who.json"
cd ~/CandySculptures && .venv/bin/python rating/spotcheck.py score "$dir"
