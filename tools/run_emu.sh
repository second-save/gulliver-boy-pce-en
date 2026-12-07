#!/bin/sh
# Headless Mesen run of a .cue with tools/boot.lua. Usage: TM2_KEYS=... TM2_FRAMES=... tools/run_emu.sh [CUE] [OUTDIR]
# Uses the project's portable Mesen (tools/mesen, settings.json + Firmware beside the executable).
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CUE="${1:-$ROOT/Far East of Eden - Tengai Makyou II - Manji Maru (Japan)/Far East of Eden - Tengai Makyou II - Manji Maru (Japan)/Far East of Eden - Tengai Makyou II - Manji Maru (Japan).cue}"
OUT="${2:-$ROOT/work/emu}"
mkdir -p "$OUT"
# Backup RAM changes the boot (a file-select screen appears once a save exists), so start empty unless TM2_KEEP_SAV=1.
[ -n "$TM2_KEEP_SAV" ] || rm -f "$ROOT/tools/mesen/Mesen.app/Contents/MacOS/Saves/$(basename "$CUE" .cue).sav"
TM2_OUT="$OUT" "$ROOT/tools/mesen/Mesen.app/Contents/MacOS/Mesen" --testRunner --timeout="${TM2_TIMEOUT:-300}" "$CUE" "$ROOT/tools/boot.lua" >/dev/null 2>&1
