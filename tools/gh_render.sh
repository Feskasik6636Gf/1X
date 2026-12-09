#!/usr/bin/env bash
# Запуск рендера на GitHub Actions и скачивание результата.
# Usage: gh_render.sh <scene.py> <frames> <samples> <outdir> [post=1] [denoise=0]
set -euo pipefail
REPO=feskasik6636gf/1x; BR=$(git rev-parse --abbrev-ref HEAD)
BEFORE=$(gh api "repos/$REPO/actions/runs?per_page=1" --jq '.workflow_runs[0].id // 0')
gh api -X POST repos/$REPO/actions/workflows/render.yml/dispatches -f ref="$BR" -f inputs[scene]="$1" \
  -f inputs[engine]=CYCLES -f inputs[frames]="$2" -f inputs[samples]="$3" -f inputs[post]="${5:-1}" -f inputs[denoise]="${6:-0}"
RUN=$BEFORE; while [[ "$RUN" == "$BEFORE" ]]; do sleep 5; RUN=$(gh api "repos/$REPO/actions/runs?per_page=1" --jq '.workflow_runs[0].id'); done
echo "run $RUN"
until s=$(gh api repos/$REPO/actions/runs/$RUN --jq '.status+" "+(.conclusion//"")'); [[ $s == completed* ]]; do sleep 15; done
echo "$s"; [[ "$s" == "completed success" ]] || exit 1
A=$(gh api repos/$REPO/actions/runs/$RUN/artifacts --jq '.artifacts[0].id')
mkdir -p "$4"; gh api repos/$REPO/actions/artifacts/$A/zip > "$4/a.zip"; (cd "$4" && unzip -oq a.zip && rm a.zip); ls "$4"
