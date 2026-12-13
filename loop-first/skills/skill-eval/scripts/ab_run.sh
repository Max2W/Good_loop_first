#!/usr/bin/env bash
# A/B runner: each task with and without a plugin, in throwaway copies.
# Usage: ab_run.sh TASKS_DIR RESULTS_DIR --plugin-dir DIR [--runs N] [--model M]
# Each TASKS_DIR/<task>/ holds the starting files and task.md (the prompt).
set -euo pipefail
TASKS=$1; OUT=$2; shift 2
PLUGIN=""; RUNS=2; MODEL=""
while [[ $# -gt 0 ]]; do
  case $1 in
    --plugin-dir) PLUGIN=$2; shift 2;;
    --runs) RUNS=$2; shift 2;;
    --model) MODEL="--model $2"; shift 2;;
    *) echo "unknown arg $1" >&2; exit 2;;
  esac
done
[[ -n $PLUGIN ]] || { echo "--plugin-dir required" >&2; exit 2; }
mkdir -p "$OUT"
for task in "$TASKS"/*/; do
  name=$(basename "$task")
  for arm in without with; do
    for r in $(seq 1 "$RUNS"); do
      work=$(mktemp -d)
      cp -r "$task"/. "$work"/
      extra=()
      [[ $arm == with ]] && extra=(--plugin-dir "$PLUGIN")
      start=$(date +%s)
      ( cd "$work" && claude -p "$(cat task.md)" $MODEL "${extra[@]}" \
          --output-format json --permission-mode acceptEdits \
          --allowedTools "Bash Read Edit Write Glob Grep" ) \
          > "$OUT/${name}.${arm}.${r}.json" 2> "$OUT/${name}.${arm}.${r}.err" || true
      echo "$name $arm $r $(( $(date +%s) - start ))s" | tee -a "$OUT/timing.txt"
      tar -C "$work" -czf "$OUT/${name}.${arm}.${r}.final.tgz" . && rm -rf "$work"
    done
  done
done
echo "Done. Grade each *.json transcript + *.final.tgz against the rubric with a fresh agent."
