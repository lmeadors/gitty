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

## 2026-12-17 — repo-bootstrap/project-setup
**What happened:** step 5 calls `/claude-code-setup:claude-automation-recommender`, but the `claude-code-setup` plugin isn't installed, so the skill can't be invoked.
**Cause:** project-setup depends on a plugin from `claude-plugins-official` without checking it's installed or declaring the dependency.
**Fix/resolution:** followed the recommender's SKILL.md directly from the marketplace clone (`~/.claude/plugins/marketplaces/claude-plugins-official/plugins/claude-code-setup/skills/claude-automation-recommender/`). Fixed in claude-skills PR #2 (`ff45a7f`, repo-bootstrap 1.1.0): step 5 now checks the skill is available and offers install, one-off use from the marketplace clone, or skip.
