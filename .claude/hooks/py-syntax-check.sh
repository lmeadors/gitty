#!/usr/bin/env bash
# PostToolUse hook: compile-check an edited .py file.
# exit 2 sends the error back to Claude so it fixes the edit.

f=$(jq -r '.tool_input.file_path // empty')
case "$f" in
  *.py) python3 -m py_compile "$f" || exit 2 ;;
esac
exit 0
