# Proposal: make the version schemes agree

Status: **proposal.** Only #1 and #2 below are done: they were fixed before 1.12.0 (decisions D and E). The tables show the maths as it was before that fix. Follows lmeadors/gitty#17, which moved each project type's version maths into a `VersionScheme` (`gitty/gitty_version_scheme.py`) without changing behaviour.

## Summary

The schemes look very different, but most of the differences don't matter, because only one command reads their output:

- **Releases from trunk already agree** across all six types.
- **Releases from a stabilization branch (`x.y/<trunk>`) agree** except in gradle, where they crash.
- **Everything else** is on paths nothing reads, or on a path gitty shouldn't offer (releasing from `x.y/releases`).

So making the schemes agree is mostly about **deciding what to delete**, plus two bug fixes. The real differences between file formats (dev suffix, how many parts a version may have) stay, in a small per-format piece.

## What reads the scheme keys

Only `gitty/gitty_command_release.py` reads them, apart from a check that warns when a key is missing (`verify_context_has_version_info`). Nothing in `plugin_samples/` reads them. Release is offered on any branch that isn't a task:

| key | trunk release (`_steps_from_master`) | line release (`_steps_from_point`, any other non-task branch) |
|---|---|---|
| `new_stabilization_branch` | read | – |
| `new_release_branch` | read | – |
| `release_version` | read | read |
| `next_stable_version` | read | read |
| `next_master_version` | read | – |
| `current_release_branch` | – | read |
| `current_version` | shown by `head`/`show` only | |
| `new_stabilization_version` | **never read** | |
| `hotfix` | **never read** (and the README says gitty has "no hotfix concept") | |

`parent_version_branch` is not a scheme key. `GittyCommand.get_version_info` derives it, and `parent` and trunk release read it.

## Output of each scheme today

These were generated from the code: `1.2.0<dev>` on trunk and trunk tasks, `1.2.3<dev>` on `1.2/master` and `1.2/tasks/foo`, and a tagged `1.2.3` on `1.2/releases`. **Bold** cells are the ones a release actually reads.

### Trunk (`master`): everything read agrees

| scheme | new_stabilization_branch | new_release_branch | release_version | next_stable_version | next_master_version |
|---|---|---|---|---|---|
| maven | **1.2/master** | **1.2/releases** | **1.2.0** | **1.2.1-SNAPSHOT** | **1.3.0-SNAPSHOT** |
| pip | **1.2/master** | **1.2/releases** | **1.2.0** | **1.2.1.dev0** | **1.3.0.dev0** |
| node | **1.2/master** | **1.2/releases** | **1.2.0** | **1.2.1** | **1.3.0** |
| version_file | **1.2/master** | **1.2/releases** | **1.2.0** | **1.2.1-dev** | **1.3.0-dev** |
| gradle | **1.2/master** | **1.2/releases** | **1.2.0** | **1.2.1-SNAPSHOT** | **1.3.0-SNAPSHOT** ¹ |
| xcode | **1.2/master** | **1.2/releases** | **1.2.0** | **1.2.1.dev** | **1.3.0.dev** |

¹ gradle keeps the patch number, so trunk at `1.2.5-SNAPSHOT` would give `1.3.5-SNAPSHOT`. Trunk is normally `X.Y.0`, so this rarely shows.

### Stabilization branch (`1.2/master`): agrees except gradle

| scheme | current_release_branch | release_version | next_stable_version |
|---|---|---|---|
| maven, node, version_file, pip, xcode | **1.2/releases** | **1.2.3** | **1.2.4** + dev suffix |
| gradle | **not set: `gitty help` and `gitty r` crash with `KeyError`** | 1.2.3 | 1.2.4-SNAPSHOT |

### Paths nothing reads, or that shouldn't be offered

| where | difference |
|---|---|
| `new_*` off trunk | maven, node and pip build a nested ecosystem from the full version (`1.2.3/master`, starting at `1.2.3.0-SNAPSHOT`, `1.2.3.0.dev0` or `1.2.3.0`). version_file returns `None`. gradle and xcode always return `1.2/...`. **No command creates a nested ecosystem**, so all of this is dead. (`1.2.3.0` would also be an invalid npm version.) |
| tasks | pip returns `new_*` branches on trunk tasks and a `current_release_branch` for any 2-part branch name. gradle and xcode return everything on every branch. Release isn't offered on tasks, so none of it is read. |
| `new_stabilization_version` | maven, pip, node and version_file start at the current version. xcode uses `next_stable_version` (`1.2.1.dev` on trunk). gradle returns `1.2`, which isn't a version. Never read. |
| `hotfix` | most schemes: the version is tagged. gradle: no `SNAPSHOT` suffix. xcode: the patch has no `.dev`. Never read. |
| `x.y/releases` | release is offered there (only tasks are excluded). On a tagged `1.2.3`, pip offers to check out `1/releases` and tag `1.2`; the others would re-tag `1.2.3`, which fails because the tag exists. Either way, releasing from a release branch isn't a meaningful workflow. |
| `next_stable_version` | maven and node bump the last number, the others the third. These differ only for 4-part versions, which only the dead nested-ecosystem path produces. |

## Each difference, classified

| # | difference | kind | effect today | proposal |
|---|---|---|---|---|
| 1 | gradle never sets `current_release_branch` | workflow drift | **bug:** crash on `x.y/<trunk>` | **done:** taken from the branch name, like maven |
| 2 | release offered on `x.y/releases` (pip's `1/releases` / `1.2` is a symptom) | workflow (release command) | **bug:** offers broken or failing steps | **done:** release is unavailable when `a_release` |
| 3 | where `current_release_branch` comes from (branch name vs version) | workflow drift | none: same value on every path that reads it | use the branch name (`branch_parts[0]/<release_prefix>`): the release branch belongs to the line you're on, whatever the version says |
| 4 | `new_*` off trunk / nested ecosystems | workflow drift, dead | none | return `None` off trunk (as version_file does), unless you want nested ecosystems as a feature (decision B) |
| 5 | values on task branches | workflow drift | none | use the branch shape the task belongs to, or `None` |
| 6 | `hotfix` key, three meanings | dead | none | delete the key (decision A) |
| 7 | `new_stabilization_version`, five behaviours, one invalid | dead | none | delete the key (decision A) |
| 8 | gradle `next_master_version` keeps the patch | workflow drift | only if trunk's patch isn't 0 | `X.(Y+1).0` + suffix, like the others |
| 9 | bump last number vs third | workflow drift | only for 4+ part versions | bump the patch (third); allow no 4+ part versions (#4) |
| 10 | dev suffixes (`-SNAPSHOT`, `.dev0`, `-dev`, `.dev`, none) | **format rule** | correct | keep, in the per-format piece |
| 11 | maximum version parts (npm: 3; maven, PEP 440: more) | **format rule** | correct only because #4 is dead | moot if #4 goes; otherwise the format must say |
| 12 | node has no dev suffix | **format choice** (semver allows `1.2.3-dev.0`) | correct | decision C |
| 13 | xcode `.dev` (no number) and two plist fields | **format rule** | correct | keep, in the per-format piece |
| 14 | the patterns versions must match, and the exceptions bad versions raise | drift | different errors for bad input | each format checks its pattern and raises `ValueError` with the expected form, like version_file |

## Proposed design

**One shared set of workflow maths**, plus **one small format class per file format**:

```python
class VersionFormat:            # per format: ~10-20 lines each
    def parse(self, version) -> (major, minor, patch, is_dev)   # ValueError on a bad version
    def format(self, major, minor, patch, dev) -> str

class VersionScheme:            # shared: the workflow maths, once
    def __init__(self, version_format): ...
    def compute(self, current_version, context) -> dict
        # trunk:           new_* = X.Y/<trunk>, X.Y/<release_prefix>
        # stabilization:   current_release_branch = branch_parts[0]/<release_prefix>
        # everywhere:      release_version = X.Y.Z; next_stable = X.Y.(Z+1)+dev; next_master = X.(Y+1).0+dev
        # otherwise None
```

The formats would be `SnapshotFormat` (maven, gradle), `Pep440DevFormat` (pip), `SemverDevFormat` (version_file), `PlainFormat` (node) and `XcodeBundleFormat`. xcode still reads two plist fields; its format would join and split them. `parent_version_branch` (below) could move into the shared maths too.

This is roughly `SemverDevScheme`'s current logic, generalised. It is the cleanest of the current schemes and already matches the "Proposal" column.

## Decisions for you

- **A. Delete `hotfix` and `new_stabilization_version`?** Nothing reads them, and the README says gitty has no hotfix concept. The risk is a user's own plugin in `~/.gitty/` reading them. I recommend deleting both and noting it in the release notes.
- **B. Nested ecosystems (`1.2.3/master` off `1.2/master`): drop or build?** Today they're half-built and unused. I recommend dropping them. "Every version line can be patched" is already true without them.
- **C. Node: keep plain `X.Y.Z` or use `X.Y.Z-dev.0`?** Plain means trunk and released versions look the same, so you can't tell a released commit from a development one. Changing it changes the version format for existing node users. I recommend keeping plain for now, as a separate decision.
- **D. Release on `x.y/releases`: make it unavailable?** I recommend yes. It's a release-command change, not a scheme change.
- **E. Ship the two bugs (#1 gradle crash, #2 release on `x.y/releases`) first as a patch?** They're small and user-visible, and don't need the redesign.

## Suggested order

1. ~~Fix #1 and #2 (decisions D and E), with tests.~~ Done before 1.12.0.
2. Delete the dead keys (decision A) and the nested-ecosystem branches (decision B).
3. Introduce `VersionFormat` and the shared `VersionScheme`, then move the types over one at a time. The scheme tests in `tests/test_gitty_version_scheme.py` change to the agreed values. The project-type tests should only change for the cases in #3–#9.

## Found along the way (not scheme maths)

- **The `task` command is offered on `x.y/releases` with a `None` prefix.** `gitty help` there shows `git checkout -b None123234_sample_task_here`. `GittyTask.is_available` excludes tasks but not release branches, and `add_branch_info_to_context` sets `task_prefix = None` on release branches.
- **`parent_version_branch` (`GittyCommand.get_version_info`) uses pip-shaped maths.** A stabilization branch whose version has 4 parts or fewer gets `<trunk>` as its parent, and one with more gets `X.Y.Z/<trunk>`. It works for every current format only because none has more than 4 parts on a normal line. It belongs with the shared maths.
