#!/usr/bin/env bash
# Recognizability loop driver (Jaden). Run in tmux on manticore:
#   tmux new -d -s recog 'bash ~/CandySculptures/recog/loop.sh'
# Each iteration is a fresh Opus `claude -p` (no context growth). Every VAL_EVERY
# iterations the held-out validator (outside the repo, Sol only) appends to VALIDATION.log.
# Stops on recog/DONE, recog/STOP, or MAX_ITERS. Usage-limit errors back off an hour.
set -u
REPO=~/CandySculptures; HOLD=~/candy-heldout
CLAUDE=${CLAUDE:-~/.local/bin/claude}; OPUS=${OPUS:-opus}
MAX_ITERS=${MAX_ITERS:-40}; VAL_EVERY=${VAL_EVERY:-3}
cd "$REPO"; mkdir -p recog/logs
for i in $(seq 1 "$MAX_ITERS"); do
  [ -e recog/DONE ] || [ -e recog/STOP ] && { echo "stopping: $(ls recog/DONE recog/STOP 2>/dev/null)"; break; }
  git checkout -q jaden
  log=recog/logs/iter-$(date +%m%d-%H%M).log
  echo "== iteration $i $(date)" | tee -a recog/logs/loop.log
  "$CLAUDE" -p --model "$OPUS" --settings "$HOLD/opus-settings.json" --dangerously-skip-permissions \
    "You are iteration $i of the recognizability loop. Read recog/PROGRAM.md and follow it exactly." \
    < /dev/null > "$log" 2>&1
  rc=$?; echo "   exit $rc" >> recog/logs/loop.log
  if grep -qiE "usage limit|rate limit|limit reached" "$log"; then echo "   usage limit, sleeping 1h" >> recog/logs/loop.log; sleep 3600; continue; fi
  if [ $((i % VAL_EVERY)) -eq 0 ] && [ -e recog/render.py ]; then
    bash "$HOLD/validate.sh" >> recog/logs/loop.log 2>&1
  fi
done
echo "loop finished $(date)" >> recog/logs/loop.log
