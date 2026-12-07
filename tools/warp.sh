#!/bin/sh
# Debug warp from a cold boot (empty backup RAM): New Game, classroom at ~17600, then the game's own map change
# (tools/boot.lua TM2_GOTO: lib $24 fn 0) to MAP with ENTRY. Cold boot every time: battle modules sit in Arcade
# Card RAM from boot, so states of an older build carry its old battle text.
# usage: tools/warp.sh CUE OUTDIR MAP ENTRY [FRAMES_AFTER] [KEYS_AFTER]  -> OUTDIR/f*.png, OUTDIR/warp.mss (end)
#   KEYS_AFTER use frames relative to the warp (e.g. "60-63:i"); other TM2_* env vars pass through (TM2_JMP...).
#   Maps: 20 entry 10 = debug world (DEVMAP0); 36 entry 10 = battle test (with TM2_JMP=8124:8156:a9f0a289, walk
#   right twice and press i at the old man: a test battle starts, 0x4C2's battle menu).
#   Never run two cold boots at once: every build shares one .sav name.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CUE="$1"; OUT="$2"; MAP="$3"; ENT="$4"; X="${5:-600}"; KA="$6"
B=17900
K="1500-1505:run;2100-2105:run;2700-2705:run;3000-3005:i"
for k in $(echo "$KA" | tr ';' ' '); do
  lo=${k%%-*}; rest=${k#*-}; hi=${rest%%:*}; btn=${rest#*:}
  K="$K;$((B + lo))-$((B + hi)):$btn"
done
mkdir -p "$OUT"
TM2_TIMEOUT=1200 TM2_GOTO="$B:$MAP:$ENT" TM2_FRAMES=$((B + X)) TM2_EVERY="${TM2_EVERY:-$((B + X))}" TM2_KEYS="$K" \
  TM2_SAVE="$((B + X - 5)):$OUT/warp.mss" "$ROOT/tools/run_emu.sh" "$CUE" "$OUT"
ls "$OUT"/f*.png | tail -1
