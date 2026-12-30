#!/usr/bin/env bash
# A/B runner: each task under each arm, in throwaway copies.
# Usage: ab_run.sh TASKS_DIR RESULTS_DIR [--plugin-dir DIR] [--overlay NAME=DIR ...] [--runs N] [--model M]
#   --plugin-dir DIR     adds two arms: "without" and "with" the plugin
#   --overlay NAME=DIR   adds an arm whose files (CLAUDE.md, .claude/...) are copied over the task
# Each TASKS_DIR/<task>/ holds the starting files and task.md (the prompt). Files named
# hidden_* are kept from the agent and put back afterwards for grading.
set -euo pipefail
TASKS=$1; OUT=$2; shift 2
PLUGIN=""; RUNS=2; MODEL=(); ARMS=(); DIRS=()
while [[ $# -gt 0 ]]; do
  case $1 in
    --plugin-dir) PLUGIN=$(cd "$2" && pwd); shift 2;;
    --overlay)
      [[ $2 =~ ^[A-Za-z0-9_-]+=.+ && -d ${2#*=} ]] || { echo "--overlay needs NAME=existing folder: $2" >&2; exit 2; }
      ARMS+=("${2%%=*}"); DIRS+=("${2#*=}"); shift 2;;
    --runs) RUNS=$2; shift 2;;
    --model) MODEL=(--model "$2"); shift 2;;
    *) echo "unknown arg $1" >&2; exit 2;;
  esac
done
if [[ -n $PLUGIN ]]; then ARMS+=(without with); DIRS+=("" ""); fi
[[ ${#ARMS[@]} -gt 0 ]] || { echo "give --plugin-dir or at least one --overlay" >&2; exit 2; }
mkdir -p "$OUT"
failed=0
for task in "$TASKS"/*/; do
  name=$(basename "$task")
  for i in "${!ARMS[@]}"; do
    arm=${ARMS[$i]}
    for r in $(seq 1 "$RUNS"); do
      work=$(mktemp -d)
      cp -r "$task"/. "$work"/
      rm -rf "$work"/hidden_*
      [[ -z ${DIRS[$i]} ]] || cp -r "${DIRS[$i]}"/. "$work"/
      extra=()
      [[ $arm != with || -z $PLUGIN ]] || extra=(--plugin-dir "$PLUGIN")
      start=$(date +%s); status=ok
      ( cd "$work" && claude -p "$(cat task.md)" ${MODEL[@]+"${MODEL[@]}"} ${extra[@]+"${extra[@]}"} \
          --output-format stream-json --verbose --permission-mode acceptEdits \
          --allowedTools "Bash Read Edit Write Glob Grep" ) \
          > "$OUT/${name}.${arm}.${r}.jsonl" 2> "$OUT/${name}.${arm}.${r}.err" || { status=FAILED; failed=$((failed + 1)); }
      echo "$name $arm $r $(( $(date +%s) - start ))s $status" | tee -a "$OUT/timing.txt"
      for h in "$task"/hidden_*; do [[ ! -e $h ]] || cp -r "$h" "$work"/; done
      tar -C "$work" -czf "$OUT/${name}.${arm}.${r}.final.tgz" . && rm -rf "$work"
    done
  done
done
echo "Done, $failed failed. Leave failed runs out of the scores and report how many there were."
echo "Next: ablation.py blind, then grade against the rubric with a fresh agent."
