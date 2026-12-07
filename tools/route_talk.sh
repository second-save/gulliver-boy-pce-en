#!/bin/sh
# Reach the first classroom dialogue (classmate, module 0x7C2 res 4 msg 3) on any build.
# usage: tools/route_talk.sh CUE OUTDIR [EXTRA_FRAMES] [cold]   -> OUTDIR/f*.png, OUTDIR/talk.mss (dialogue open)
# Default: from the pre-classroom save (module not loaded yet, so the build's own text is used; the boot banks
# - text engine, font - are the ORIGINAL ones). "cold": boot from scratch, needed for code or font changes.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CUE="$1"; OUT="$2"; X="${3:-200}"; MODE="$4"
KEEP=1
if [ "$MODE" = cold ]; then  # empty backup RAM (every build shares one .sav name: never run cold boots in parallel)
  B=17800; K="1500-1505:run;2100-2105:run;2700-2705:run;3000-3005:i;"; LOAD=""; KEEP=""
elif [ -n "$MODE" ]; then  # a state saved at cold-boot frame 17300 of a build with the same boot banks
  B=500; K=""; LOAD="0:$MODE"
else
  B=800; K=""; LOAD="0:$ROOT/work/emu/f17000.mss"
fi
f=$((B + 5))
for mv in right right right down down down down left left left left left left up; do
  K="$K$f-$((f + 7)):$mv;"; f=$((f + 20))
done
K="${K}$((f - 10))-$((f - 8)):i"
mkdir -p "$OUT"
TM2_TIMEOUT=900 TM2_KEEP_SAV=$KEEP TM2_LOAD="$LOAD" TM2_FRAMES=$((f + X)) TM2_EVERY=$((f + X)) TM2_KEYS="$K" \
  TM2_SAVE="$((f + X - 5)):$OUT/talk.mss" "$ROOT/tools/run_emu.sh" "$CUE" "$OUT" 2>/dev/null
ls "$OUT"/f*.png | tail -1
