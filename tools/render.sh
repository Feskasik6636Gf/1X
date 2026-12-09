#!/usr/bin/env bash
# Usage: render.sh <blender> <scene.py|scene.blend> <ENGINE> <frames: N | A-B> <samples> <outdir>
set -euo pipefail
BL="$1"; SCENE="$2"; ENGINE="$3"; FRAMES="$4"; SAMPLES="$5"; OUT="$6"
mkdir -p "$OUT/frames"; OUT="$(cd "$OUT" && pwd)"
export RENDER_ENGINE="$ENGINE" RENDER_SAMPLES="$SAMPLES"
if [[ "$FRAMES" == *-* ]]; then START="${FRAMES%-*}"; END="${FRAMES#*-}"; else START="$FRAMES"; END="$FRAMES"; fi
if [[ "$SCENE" == *.blend ]]; then ARGS=("$SCENE" --python tools/apply_settings.py)
else ARGS=(--factory-startup --python "$SCENE" --python tools/apply_settings.py); fi
"$BL" -b "${ARGS[@]}" -o "$OUT/frames/f_####" -F PNG -s "$START" -e "$END" -a
if [[ "${POST:-0}" == "1" ]]; then  # пост-обработка поверх исходных кадров
  python3 "$(dirname "$0")/post.py" "$OUT/frames" "$OUT/frames_post" && mv "$OUT/frames" "$OUT/frames_raw" && mv "$OUT/frames_post" "$OUT/frames"
fi
if [[ "$START" != "$END" ]]; then
  FPS=$("$BL" -b "${ARGS[@]}" --python-expr "import bpy;print('FPS=',bpy.context.scene.render.fps)" 2>/dev/null | grep -o 'FPS= [0-9]*' | awk '{print $2}' || echo 24)
  ffmpeg -y -loglevel error -framerate "${FPS:-24}" -start_number "$START" -i "$OUT/frames/f_%04d.png" \
    -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags +faststart "$OUT/render.mp4"
fi
N=$(ls "$OUT/frames" | wc -l)
if [[ "$N" -ge 2 && "$N" -le 9 ]]; then  # ракурсы → один лист
  ffmpeg -y -loglevel error -framerate 1 -start_number "$START" -i "$OUT/frames/f_%04d.png" -vf "tile=${N}x1" -frames:v 1 "$OUT/sheet.png"
fi
ls -la "$OUT" "$OUT/frames" | head -20
