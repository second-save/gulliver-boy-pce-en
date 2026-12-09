#!/bin/bash
# Release trailer: docs/media shots + Saturn title + CD audio track 03 -> build/release/Gulliver_Boy_PCE_EN_trailer.mp4
# (1280x720, ~55 s). Adapted from the Tengai Makyou II PCE CD trailer.
set -euo pipefail
cd "$(dirname "$0")/.."
M=docs/media
SAT=~/develop/gulliver-sat/docs/screens/dialogue.png
OUT=build/release/Gulliver_Boy_PCE_EN_trailer.mp4
TMP=build/trailer; rm -rf "$TMP"; mkdir -p "$TMP" build/release
MUSIC="Kso-Kagaku-Sekai-Gulliver-Boy_TurboGrafx-CD_JA_Rev-3/Kuusou Kagaku Sekai Gulliver Boy (Japan) (Rev 3) (Track 03).bin"
F=/System/Library/Fonts/Supplemental/Georgia.ttf
FB="/System/Library/Fonts/Supplemental/Georgia Bold.ttf"
FI="/System/Library/Fonts/Supplemental/Georgia Italic.ttf"
GOLD='#d9b45a'; FADE=0.6

card() {  # card NAME "big line" "small lines"
  magick -size 1280x720 xc:black \
    -font "$FB" -fill "$GOLD" -pointsize 56 -gravity center -annotate +0-60 "$2" \
    -font "$FI" -fill '#e8e8e8' -pointsize 30 -annotate +0+50 "$3" "$TMP/$1.png"
}
panel() {  # right-hand caption beside a 768x717 game picture
  magick -size 1280x720 xc:black \
    -font "$FB" -fill "$GOLD" -pointsize 38 -gravity west -annotate +800-30 "$2" \
    -font "$F" -fill '#e8e8e8' -pointsize 24 -annotate +800+30 "$3" "$TMP/$1.png"
}
still_clip() { ffmpeg -loglevel error -loop 1 -t "$2" -i "$TMP/$1.png" -r 30 -pix_fmt yuv420p -c:v libx264 "$TMP/$1.mp4"; }
shot_clip() {  # shot_clip NAME DURATION PICTURE (docs/media: 2x of 256x239; back to 1x, then 3x)
  local rep=(-loop 1); [[ $3 == *.gif ]] && rep=(-ignore_loop 0)
  ffmpeg -loglevel error -loop 1 -t "$2" -i "$TMP/$1.png" "${rep[@]}" -i "$3" -filter_complex \
    "[1]scale=256:239:flags=neighbor,scale=768:717:flags=neighbor[g];[0][g]overlay=16:2:shortest=0,trim=duration=$2,fps=30,format=yuv420p" \
    -c:v libx264 "$TMP/$1.mp4"
}

card c0 "Gulliver Boy" "Kuusou Kagaku Sekai Gulliver Boy\nHudson Soft, 1995"
magick -size 1280x720 xc:black \( "$SAT" -filter point -resize 720x540 \) -gravity west -geometry +40+0 -composite \
  -font "$FB" -fill "$GOLD" -pointsize 34 -gravity west -annotate +800-50 "First came the\nSEGA Saturn version..." \
  -font "$F" -fill '#e8e8e8' -pointsize 24 -annotate +800+50 "English translation\nby Second Save" "$TMP/c1.png"
card c2 "...now here comes\nthe PC Engine CD version" "\n\nSuper CD-ROM², 1995 — now in English"
panel p01 "Same story"         "The Saturn translation's script,\non the PC Engine original"
panel p02 "Animated movies"    "Subtitled in English,\nin the black band under the picture"
panel p03 "Every line"         "The whole script in English,\nwith a variable-width font"
panel p04 "Shops"              "Items, prices and\nthe buy/sell buttons"
panel p05 "Camp menu"          "Status, items and settings"
panel p06 "Battles"            "Command buttons redrawn\nin English"
panel p07 "Battle pop-ups"     "MISS, SHOCK!! and the\nstatus icons too"
panel p08 "24 movies"          "Every animated scene\nwith dialogue is subtitled"
card c9 "v1.0 — out now" "github.com/second-save/gulliver-boy-pce-en\nPatch Track 02 with xdelta · needs the Japanese disc (Rev 3)"

still_clip c0 4; still_clip c1 5; still_clip c2 4
shot_clip p01 4 $M/title.png
shot_clip p02 8 $M/movie.gif
shot_clip p03 7 $M/dialogue.gif
shot_clip p04 4 $M/shop.png
shot_clip p05 4 $M/menu.png
shot_clip p06 4 $M/battle.png
shot_clip p07 4 $M/battle2.png
shot_clip p08 4 $M/movie2.png
still_clip c9 6

CLIPS=(c0 c1 c2 p01 p02 p03 p04 p05 p06 p07 p08 c9)
args=(); for c in "${CLIPS[@]}"; do args+=(-i "$TMP/$c.mp4"); done
filt=""; prev="[0]"; off=0
for i in $(seq 1 $((${#CLIPS[@]} - 1))); do
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$TMP/${CLIPS[$((i-1))]}.mp4")
  off=$(echo "$off + $d - $FADE" | bc)
  filt+="$prev[$i]xfade=transition=fade:duration=$FADE:offset=$off[v$i];"; prev="[v$i]"
done
total=$(echo "$off + $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$TMP/c9.mp4")" | bc)

# Music: raw CD audio (s16le 44.1k stereo), skip the 2 s lead-in, fade in and out
ffmpeg -loglevel error -y "${args[@]}" -f s16le -ar 44100 -ac 2 -ss 2 -i "$MUSIC" -filter_complex \
  "${filt}[${#CLIPS[@]}]atrim=duration=$total,afade=in:d=1,afade=out:st=$(echo "$total - 3" | bc):d=3[a]" \
  -map "$prev" -map "[a]" -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "$OUT (${total}s)"
