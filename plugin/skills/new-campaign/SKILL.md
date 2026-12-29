---
name: new-campaign
description: Create a new D&D campaign with Claude as DM (solo or for a group) - a short conversation about tone and characters, SRD 2024 rules, one-call character creation, a secret plan written out of the player's sight - and choose how campaigns are saved and kept private. Use for "start a new campaign", "make a character", or "where are my campaigns saved / back them up". For a ready-made first adventure use dnd-dm:play.
---

# New campaign

`<data dir>` is where campaigns live: `dnd/` in the project unless `.claude/dnd-dm.json` says otherwise.

## 1. Ask once

One message, or one set of choices, and accept "surprise me" for any of it:

- What kind of story, and one thing to keep out of it.
- Who is playing: solo, or how many, on phones or around one screen.
- Each character: species, class, name, and **one thing they'd risk their neck for** (a person, a debt, a place). That last one drives the campaign.

## 2. Set it up

1. If the project isn't opted in (no D&D context at session start): `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dnd_setup.py" optin [--data-dir <dir>]`. The game server notices by itself.
2. `create_campaign(name, description, rules_version="2024")` and `create_character` for each character (below). The SRD 2024 rules and corrections load with the campaign.
3. `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/play.py" files "<name>"` (`--party` for a group) adds the plan, setting and table files. Then write `setting.md`: tone, what to keep out, each character's hook. Half a page.

## Characters

One `create_character` call does the whole sheet: species, class, background, and

- `ability_method="standard_array"` with scores placed for the class (or `manual` with rolled scores: `4d6kh3` six times),
- `background_bonuses`: +2 and +1, or +1 to three, among the background's abilities,
- `skills`: the class's picks, by name; `kit`: "A" or "B" for class and background gear; `spells` for casters.

It equips them, sets HP and AC, and ends with `STILL OPEN: ...` for anything undecided. Settle those with `add_features`, `add_spell` and `update_character` (name them plainly, e.g. "Expertise: Stealth and Perception", so the sheet and the brief count them), and tell the player what they have in three lines, not a stat dump. SRD backgrounds are Acolyte, Criminal, Sage and Soldier; dress them up as anything.

## The secret plan

The `worldkeeper` agent writes it, out of the player's sight, in two halves so that play starts soon. With no plan, play drifts into wandering around asking questions, so don't skip either.

1. Give the player something to read: who their character is in three lines, and that their story is being written.
2. **Open:** hand the agent everything it needs in the prompt, so it doesn't go looking: "open the plan", the two paths `play.py files` printed, tone and limits, number of players, and each character's name, class, level and what they'd risk their neck for. Wait for it (`run_in_background: false`).
3. **Finish:** start it again with "finish the plan", the same paths, and `run_in_background: true`. Don't wait and don't mention it: read `CAMPAIGN_ARC.md` sections 1 and 4 and the opening, and play the scene. When it reports back, say nothing to the player; read the rest of the file before the next exchange.

Then `dnd-dm:play`, section 3.

## Saving campaigns

Do this after the first session, not before it. Read `${CLAUDE_SKILL_DIR}/saving-campaigns.md` (where it says `<plugin root>`, use `${CLAUDE_PLUGIN_ROOT}`) and follow it: it covers the separate private repo, keeping campaigns in the project's own repo, and the public option, and writes the data dir's `.gitignore`. The plugin's guard hook asks for approval before campaign data is pushed to a public repo.
