#!/usr/bin/env python3
# PreToolUse hook: block hand edits to the version= line in the repo's setup.py.
# versions are owned by `gitty r` (and the release workflow checks tag == version),
# so a manual bump breaks releases. exit 2 blocks the tool call and tells Claude why.

import json
import os
import sys

MESSAGE = ('setup.py version is managed by gitty r - change it with gitty, not by hand '
           '(for a merge conflict on that line, use git checkout --ours/--theirs setup.py)')


def version_lines(text):
    return [line.strip() for line in (text or '').splitlines() if line.strip().startswith('version=')]


def main():
    data = json.load(sys.stdin)
    tool = data.get('tool_name', '')
    tool_input = data.get('tool_input', {})

    project_dir = os.environ.get('CLAUDE_PROJECT_DIR', os.getcwd())
    target = os.path.realpath(os.path.join(project_dir, 'setup.py'))
    file_path = tool_input.get('file_path', '')
    if not file_path or os.path.realpath(file_path) != target:
        return 0

    if tool == 'Write':
        # compare the version line in the new content with the file on disk
        if not os.path.exists(target):
            return 0
        with open(target) as f:
            current = version_lines(f.read())
        changed = version_lines(tool_input.get('content')) != current
    elif tool == 'MultiEdit':
        changed = any(version_lines(e.get('old_string')) != version_lines(e.get('new_string'))
                      for e in tool_input.get('edits', []))
    else:  # Edit
        changed = version_lines(tool_input.get('old_string')) != version_lines(tool_input.get('new_string'))

    if changed:
        print(MESSAGE, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
