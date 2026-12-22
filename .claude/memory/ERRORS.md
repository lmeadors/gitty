# ERRORS.md

Log of skill defects and runtime failures for this repo, so they aren't silently rediscovered/refixed.

Add an entry when:
- A skill run fails or produces wrong output because of bad input, an edge case, or unexpected data — note what happened and how it was resolved.
- A defect is found in a SKILL.md's own instructions/logic (not a one-off bad input) — note what was wrong and the fix (or link to the commit that fixed it).

Format:

```
## YYYY-MM-DD — <plugin/skill name>
**What happened:** ...
**Cause:** ...
**Fix/resolution:** ...
```

Newest entries at the top.

## 2026-12-21 — release (1.12.0, run from a Claude Code cloud session)
**What happened:** `gitty r` snapped 1.12.0 locally in the cloud container, then step 3's atomic push was refused with HTTP 403. Nothing reached GitHub, but the session's earlier report read as if the release existed, and the user went looking for `1.12/*` branches that weren't there. The user then reran `gitty r` and pushed from their own machine.
**Cause:** cloud sessions can push only their own `claude/...` branch: `main`, `x.y/*` and tags are refused by the session's git proxy. The skill doesn't check push access before snapping. Also, step 5's smoke test in a `git init`-only repo hit a separate crash (`KeyError: 'tags_on_commit'` in a repo with no commits, fixed for 1.12.1); the check needs a repo with at least one commit.
**Fix/resolution:** not yet fixed in the skill. It should check push access before step 2, and from a session that can't push, hand the user the commands for steps 2–3 instead of snapping. Step 5's scratch repo should get an initial commit.

## 2026-12-17 — repo-bootstrap/project-setup
**What happened:** step 5 calls `/claude-code-setup:claude-automation-recommender`, but the `claude-code-setup` plugin isn't installed, so the skill can't be invoked.
**Cause:** project-setup depends on a plugin from `claude-plugins-official` without checking it's installed or declaring the dependency.
**Fix/resolution:** followed the recommender's SKILL.md directly from the marketplace clone (`~/.claude/plugins/marketplaces/claude-plugins-official/plugins/claude-code-setup/skills/claude-automation-recommender/`). Fixed in claude-skills PR #2 (`ff45a7f`, repo-bootstrap 1.1.0): step 5 now checks the skill is available and offers install, one-off use from the marketplace clone, or skip.
