#!/usr/bin/env python3
# PreToolUse hook (Bash): block commands that move or delete published version tags,
# and blanket pushes. X.Y.Z tags are what release.yml publishes to PyPI, so a moved
# tag no longer matches what was shipped. exit 2 blocks the tool call and tells Claude why.

import json
import re
import shlex
import sys

VERSION = re.compile(r'^(refs/tags/)?\d+\.\d+\.\d+$')
SEPARATORS = {';', '&&', '||', '|', '&', '\n'}

TAG_MESSAGE = ('version tags are published to PyPI - do not move or delete them; '
               'release the next patch with gitty r instead (if a tag truly must move, the user runs it)')
PUSH_ALL_MESSAGE = ('git push --all/--tags/--mirror pushes everything local - push releases by name '
                    'with the atomic push from /release (git push --atomic origin <branches> <tag>)')


def segments(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|')
    lexer.whitespace_split = True
    current = []
    for token in lexer:
        if token in SEPARATORS:
            if current:
                yield current
            current = []
        else:
            current.append(token)
    if current:
        yield current


def git_args(tokens):
    # the arguments after "git [-C dir] [-c k=v] <subcommand>", or None if this isn't git
    if not tokens or tokens[0].rsplit('/', 1)[-1] != 'git':
        return None, []
    i = 1
    while i < len(tokens) and tokens[i].startswith('-'):
        i += 2 if tokens[i] in ('-C', '-c') else 1
    if i >= len(tokens):
        return None, []
    return tokens[i], tokens[i + 1:]


def is_version_ref(ref):
    return bool(VERSION.match(ref))


def check(subcommand, args):
    if subcommand == 'tag':
        flags = {a for a in args if a.startswith('-')}
        names = [a for a in args if not a.startswith('-')]
        if flags & {'-f', '--force', '-d', '--delete'} and any(is_version_ref(n) for n in names):
            return TAG_MESSAGE
    if subcommand == 'push':
        flags = {a.split('=', 1)[0] for a in args if a.startswith('-')}
        refs = [a for a in args if not a.startswith('-')]
        if flags & {'--all', '--tags', '--mirror'}:
            return PUSH_ALL_MESSAGE
        forced = bool(flags & {'-f', '--force', '--force-with-lease', '--force-if-includes'})
        deleting = bool(flags & {'-d', '--delete'})
        for ref in refs:
            plus = ref.startswith('+')
            ref = ref.lstrip('+')
            src, colon, dst = ref.rpartition(':')
            target = dst if colon else ref
            if not is_version_ref(target):
                continue
            if forced or deleting or plus or (colon and src == ''):
                return TAG_MESSAGE
    return None


def main():
    data = json.load(sys.stdin)
    if data.get('tool_name') != 'Bash':
        return 0
    command = data.get('tool_input', {}).get('command', '')
    try:
        parsed = list(segments(command))
    except ValueError:
        # unbalanced quotes etc - not something we can judge; let it through
        return 0
    for tokens in parsed:
        subcommand, args = git_args(tokens)
        message = check(subcommand, args) if subcommand else None
        if message:
            print(message, file=sys.stderr)
            return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
