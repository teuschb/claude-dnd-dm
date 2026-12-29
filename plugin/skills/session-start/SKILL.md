---
name: session-start
description: Older name for dnd-dm:play, kept because existing campaign files point to it. Resumes a campaign, solo or Party Mode.
---

# Session start

Use `dnd-dm:play`, section 3 (load and begin). What changed since campaign files were written that say otherwise:

- **Rulebooks reload by themselves** with `load_campaign`. Run the old `load_rulebook` list only if `load_campaign` reports a missing one.
- Everything else in the campaign's own `CLAUDE.md` or `DM_LOOP.md` still applies and wins over the plugin's defaults.
