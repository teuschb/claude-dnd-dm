# Changelog

## Unreleased: 0.2.0

Existing campaigns load and play as before.

### Added
- **`dnd-dm:play`**, one way in for every session: first game, new campaign, or carry on.
- **The Third Bell**, a finished adventure for one to four players (levels 1 to 3) with four ready-made characters. `scripts/play.py starter` installs it.
- **The ledger**, an MCP server and hooks. It keeps the clock, positions (with distances worked out), promises and deadlines, villains' schedules, agreed flavour, who knows what, and reactions waiting for an answer. Claude gets a brief from it before every answer.
- **The `worldkeeper` agent** writes the secret plan and moves the world between sessions, out of the player's sight.
- **Dice check:** a message showing a roll that was never made is blocked.
- **Untold scenes:** if time or the story moved and the reply says next to nothing, Claude is sent back to tell it.
- A new custom campaign opens in about a minute; the rest of the plan is written while you play the first scene.
- **Crossed posts:** an answer to a player who has just posted again is held back until the new post is read.
- `watch_party.py` waits for posts; players see "DM is listening" while it runs.
- Session start lists your campaigns.

### Changed
- The skills are about half as long. `session-start` now points to `play`.
- Creating a character takes one call and gives a full sheet with gear, spells and AC.
- A project that opts in is picked up without reconnecting the server.
- Rules default to the bundled SRD 5.2; nothing else is downloaded.
- The party template no longer bans particular words. Add your own table's in `narration_rules.json`.
- Players' page redesigned (dm20): turn order, map, journal, private notes in place, light and dark.

### Fixed
- Spell slots for Paladin, Ranger and Warlock in the rules corrections. **Campaigns made earlier keep their own copy**; copy `templates/rulebooks/custom/srd_2024_class_progression.json` into the campaign's `rulebooks/custom/` to get it.
- A character at 0 HP keeps their turn for Death Saves (dm20).
