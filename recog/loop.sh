#!/usr/bin/env bash
# Recognizability loop driver (Jaden). Run in tmux on manticore:
#   tmux new -d -s recog 'bash ~/CandySculptures/recog/loop.sh'
# Each iteration is a fresh `claude -p` (no context growth), Sonnet by default (MODEL=opus for
# the dearer one). Every VAL_EVERY finished iterations the held-out validator (outside the
# repo, judged by Sol) appends to VALIDATION.log; VAL_FIRST=1 also validates before iteration 1.
# Stops on recog/DONE, recog/STOP, or MAX_ITERS finished iterations.
# A usage-limit hit does NOT count as an iteration: the loop naps NAP seconds and runs the same
# iteration again (the 2026-12-03 run burned 34 iterations in 40 minutes on limit errors).
# Three fast failures in a row for any other reason stop the loop.
set -u
REPO=~/CandySculptures; HOLD=~/candy-heldout
CLAUDE=${CLAUDE:-~/.local/bin/claude}; MODEL=${MODEL:-sonnet}
MAX_ITERS=${MAX_ITERS:-40}; VAL_EVERY=${VAL_EVERY:-3}; VAL_FIRST=${VAL_FIRST:-0}
NAP=${NAP:-900}; MAX_NAPS=${MAX_NAPS:-60}
LIMIT_RE='hit your .{0,40}limit|usage limit|rate limit|limit reached|out of usage credits'
NOTIFY=~/Documents/brain/claude-skills/notify_lil_gadget/notify_lil_gadget.sh
cd "$REPO"; mkdir -p recog/logs
LOG=recog/logs/loop.log
say() { echo "$*" | tee -a "$LOG"; }
ping() { [ -f "$NOTIFY" ] && bash "$NOTIFY" --priority "${2:-3}" --title "Candy recog loop" -- "$1" > /dev/null 2>&1 || true; }
naps=0
nap() {  # returns 1 when it has napped too often in a row
  naps=$((naps + 1))
  [ "$naps" -gt "$MAX_NAPS" ] && return 1
  echo "   usage limit, nap $naps of $MAX_NAPS (${NAP}s) $(date +%H:%M)" >> "$LOG"; sleep "$NAP"
}
validate() {  # 0 = a line was logged (or nothing to do), 75 = usage limit, try again later
  [ -e recog/render.py ] || return 0
  bash "$HOLD/validate.sh" >> "$LOG" 2>&1
}

i=1; fails=0; pending_val=$VAL_FIRST; why="MAX_ITERS=$MAX_ITERS reached"
say "loop started $(date), model $MODEL"
while [ "$i" -le "$MAX_ITERS" ]; do
  if [ -e recog/DONE ] || [ -e recog/STOP ]; then why="found $(ls recog/DONE recog/STOP 2>/dev/null | tr '\n' ' ')"; break; fi
  if [ "$pending_val" = 1 ]; then
    validate; rc=$?
    if [ "$rc" -eq 75 ]; then nap || { why="usage limit never lifted"; break; }; continue; fi
    pending_val=0
  fi
  git checkout -q jaden
  log=recog/logs/iter-$(date +%m%d-%H%M).log
  say "== iteration $i $(date)"
  start=$(date +%s)
  "$CLAUDE" -p --model "$MODEL" --settings "$HOLD/opus-settings.json" --dangerously-skip-permissions \
    "You are iteration $i of the recognizability loop. Read recog/PROGRAM.md and follow it exactly." \
    < /dev/null > "$log" 2>&1
  rc=$?; dur=$(( $(date +%s) - start )); echo "   exit $rc after ${dur}s" >> "$LOG"
  if tail -c 3000 "$log" | grep -qiE "$LIMIT_RE"; then
    nap || { why="usage limit never lifted"; break; }
    continue
  fi
  naps=0
  if [ "$rc" -ne 0 ] && [ "$dur" -lt 120 ]; then
    fails=$((fails + 1)); echo "   fast failure $fails: $(tail -c 300 "$log" | tr '\n' ' ')" >> "$LOG"
    [ "$fails" -ge 3 ] && { why="3 fast failures in a row, see $log"; break; }
    sleep 300; continue
  fi
  fails=0
  [ $((i % VAL_EVERY)) -eq 0 ] && pending_val=1
  i=$((i + 1))
done
[ "$pending_val" = 1 ] && validate
say "loop finished $(date): $why after $((i - 1)) iterations"
ping "Stopped on manticore: $why after $((i - 1)) iterations. $(tail -n 1 recog/VALIDATION.log 2>/dev/null | cut -c 1-110)"
