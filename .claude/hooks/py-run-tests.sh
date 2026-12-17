#!/usr/bin/env bash
# PostToolUse hook: run the unittest suite after a .py edit (~0.5s).
# exit 2 sends the tail of the output back to Claude.
# needs gitty installed in this python (pip3 install --editable .), see CONTRIB.md.

f=$(jq -r '.tool_input.file_path // empty')
case "$f" in
  *.py) ;;
  *) exit 0 ;;
esac

cd "$CLAUDE_PROJECT_DIR" || exit 0
# keep only unittest's report (stderr); tests print a lot of noise to stdout
if ! out=$(python3 -m unittest discover -q 2>&1 >/dev/null); then
  echo "unit tests failing after edit to $f:" >&2
  echo "$out" | tail -40 >&2
  exit 2
fi
exit 0
