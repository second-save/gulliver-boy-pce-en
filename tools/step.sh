#!/bin/sh
# Turn-by-turn play: tools/step.sh CUE IN.mss OUT.mss "KEYS" [FRAMES] [EVERY]
# KEYS use frames relative to the state (e.g. "5-8:right;20-24:i"); writes OUT.mss at the last frame - 5 and
# screenshots into OUT.mss.d/ every EVERY frames (default: one at the end).
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CUE="$1"; IN="$2"; OUT="$3"; KEYS="$4"; FR="${5:-120}"; EV="${6:-$FR}"
mkdir -p "$OUT.d"
TM2_KEEP_SAV=1 TM2_LOAD="0:$IN" TM2_FRAMES="$FR" TM2_EVERY="$EV" TM2_KEYS="$KEYS" TM2_SAVE="$((FR - 5)):$OUT" \
  "$ROOT/tools/run_emu.sh" "$CUE" "$OUT.d" 2>/dev/null
ls "$OUT.d" | tail -1
