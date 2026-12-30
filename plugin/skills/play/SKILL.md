---
name: play
description: Play D&D with Claude as the Dungeon Master. The front door for every session - first game ever, a ready-made starter adventure, a new campaign, or picking up where you left off; solo in chat or with friends on their phones. Use for "let's play D&D", "start a game", "continue the campaign", "resume", "session N", or before narrating anything in a campaign.
---

# Play

Get to a scene fast. The player should be reading a problem with a face on it within a minute, not watching setup. Say one short line before you start working ("Setting the table."), then nothing about tools, files or rules until the scene.

Load `dnd-dm:dm` in the same step as your first call here: it holds the rules for running the game.

## 1. Where do we stand?

If the session-start context listed campaigns, you know already. Otherwise:

`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/play.py" status`

- **One campaign, or the player named one:** go to 3.
- **Several:** ask which, most recent first.
- **None:** go to 2.

**No `dm20-protocol` or `d20-mcp` tools?** The very first start builds them and can outlast Claude Code's wait. Run `"${CLAUDE_PLUGIN_ROOT}/bin/dm20" --prewarm` (a minute or so; it says if `uv` is missing), then ask the player to type `/mcp` and choose Reconnect for the server. Don't run a game without them: no invented dice, no sheet kept in your head.

## 2. First game

Ask one question with these choices (skip whatever the player has already told you):

1. **Jump in (about a minute).** *The Third Bell*: a harbour town where the bell strikes a third time, nobody rings it, and people walk into the sea. Three to four hours, levels 1 to 3, one to four players. Pick a character:
   - **Brannoch Hale**, dwarf fighter, ex-soldier; his sister walked into the sea three nights ago
   - **Teasel Underbough**, halfling rogue; her partner vanished with both their shares
   - **Sister Ione Marsh**, human cleric; the old priest who raised her wrote that something was wrong, then stopped writing
   - **Cael Verrin**, elf wizard; the names on the bell are family names, and one of them is his
   - or your own: species, class and a name are enough
2. **Build a campaign (about ten minutes).** Use `dnd-dm:new-campaign`.

And whether anyone else is playing. If friends join from their phones, take one character per player.

To jump in:

`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/play.py" starter --pc Brannoch` (repeat `--pc` per player as `--pc "Teasel=Sam"`; `--pc none` when they make their own; `--data-dir <dir>` only if they want campaigns somewhere other than `dnd/`)

It opts the project in and copies the adventure. Then go to 3 with `The Third Bell`. For the player's own character, call `create_character` once with everything (see `dnd-dm:new-campaign`, "Characters"), then tie them in with one `ledger_update`: `stakes` (someone of theirs among the taken, or their own name on the bell; ask in one line who they've come to Marrow Quay to find), a `goal` thread in the players' words, and `who` with a square on the harbour steps.

## 3. Load and begin

In one step: `load_campaign("<name>")` and Read `<campaign folder>/CAMPAIGN_ARC.md`. In the next: `ledger_read` (skip it if the campaign has no ledger) and `get_character` for each player character. Rulebooks come back with the campaign; reload them only if `load_campaign` says some are missing.

Follow the campaign's own `CLAUDE.md`, `DM_LOOP.md` or `setting.md` where it has them: they win over this plugin's defaults. If the arc is missing or still has `<...>` placeholders, have the `worldkeeper` agent write it first (`dnd-dm:new-campaign`, "The secret plan"). Its "the plan is written" is for you; go straight to the scene.

- **Session 1:** play the arc's opening as written. No preamble, no summary of the setting; what the character already knows can come out in the scene.
- **Later sessions:** two or three sentences of story recap ending on what's unresolved, then the scene, in motion. If in-world time passed between sessions, or the last session ended on a chapter, let the `worldkeeper` agent move the world first ("take the off-screen turn").
- **Friends on phones:** `dnd-dm:party-mode`.

If the campaign has no ledger, say once that you can start one, which keeps promises, positions and the villains' plans straight; if they agree:

1. One `ledger_update` from what you've just read: `set_time`, `scene`, `who`, `stakes`, and only what is due in the next day or so. Take the time and place from the newest dated note; `game_state` may be older.
2. Start the `worldkeeper` agent with "start the ledger" and the campaign folder, `run_in_background: true`, and play on. Tell the player once that a background task is reading the secret notes, so they shouldn't open its output. It files the rest, the villains' schedule above all. When it reports back, that isn't the player speaking: answer with one line on where the scene stands, and nothing about notes, files or the ledger.
3. In the same reply, tell the player what you have as *their* side of it, in three to six short lines: what they're after, what they've promised, who is waiting on them and until when. Ask them to correct anything wrong, once, and file the corrections.

If `git config dnd.campaignStorage` is unset, mention at the END of the first session (never before the first scene) that campaigns aren't backed up yet, and offer `dnd-dm:new-campaign`, "Saving campaigns".
