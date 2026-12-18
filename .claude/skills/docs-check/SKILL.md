---
name: docs-check
description: Compare gitty's docs (README, EXAMPLE, CONTRIB, CONVERT, CLAUDE.md) against the code and report where they disagree
disable-model-invocation: true
argument-hint: "[--fix]"
---

# Check the docs against the code

The docs have drifted from the code before: a removed command (`gitty stabilize`) stayed documented, the `.gittyrc` keys were wrong (`tasks=` / `release=`), and `master` and `main` were mixed after the rename. This skill finds that kind of drift.

Read the code first. Treat the code as the truth and the docs as the claims to check. Docs: `README.md`, `EXAMPLE.md`, `CONTRIB.md`, `CONVERT.md`, `CLAUDE.md`, `plugin_samples/` comments if they describe usage.

## Checks

1. **Commands and aliases.**
   - The truth: `_bindings` in `gitty/gitty_command_*.py`, plus what `command_setup()` in `gitty/gitty_command.py` actually registers. A commented-out registration means the command is gone.
   - Flag any `gitty <word>` in the docs that isn't a binding, and any binding the README never mentions.
   - Also check what the docs say each command does against its steps (for example, `gitty r` on the trunk creates the line *and* tags `x.y.0`).
2. **`.gittyrc` keys and defaults.**
   - The truth: the defaults in `setup()` and `resolve_trunk()` in `gitty/gitty_support.py`.
   - Flag unknown keys in doc examples, wrong defaults, and descriptions of trunk detection that don't match `GitAPI.get_default_branch()` in `gitty/gitty_git_api.py`.
3. **Project types.**
   - The truth: the `gitty_project_type_*.py` files, their `is_in_use()`, and the detection order in `command_setup()`.
   - Flag listed types that don't exist, missing types, and wrong project-file names. xcode only detects the test fixture (`gitty-test/Info.plist`), so the docs shouldn't claim it's supported.
4. **Release flow.**
   - The truth: `.github/workflows/release.yml` and `.claude/skills/release/SKILL.md`.
   - Flag manual build or upload steps (`twine`, `setup.py sdist`), `git push --all` or `--tags`, the wrong TestPyPI name (it's `gitty-lmeadors`), and wrong job order or approval gates.
5. **Branch names.**
   - This repo's trunk is `main` and its lines are `x.y/main`.
   - `master` is correct only in these places:
     - git flow's branch (CONVERT.md, the git-flow hybrid `.gittyrc` example)
     - the trunk-detection fallback
     - the pre-1.10 lines
     - the "rename `master` to `main`" note
   - Flag every other `master`, and `x.y/master` used for current lines.
6. **Sample output.**
   - Spot-check shell transcripts against current output format: run `gitty help --no_color` and `gitty show --no_color` in this repo.
   - Flag leftovers like `b'...'` bytes reprs and the old `project type:` / `current version:` header (now `project type / version:`). Only flag them when they'd mislead, not for cosmetic differences.
7. **Python and tooling claims.** Check against `setup.py` (`python_requires`) and the workflow's test matrix. Flag outdated versions and `pkg_resources` / `imp` / `distutils` mentions.

## Report

- Group findings by doc, with `file:line`, what the doc says, what the code says, and the evidence (the code `file:line`).
- Lead with errors that would make a reader run something that fails or does the wrong thing. Put stale-but-harmless wording last.
- If nothing is wrong, say so in one line.

Don't edit anything unless the user passed `--fix` or asks. When fixing, change only what's wrong, keep the author's voice (asides like "Wow, that's a lot of crap." stay), and show the diff summary.
