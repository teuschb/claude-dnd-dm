# Changelog

## 0.2.2 (2027-01-01)

Moves to the current dm20. Nothing changes in play: both fixes are in dm20's optional ChromaDB search, which the plugin doesn't install.

### Fixed
- **Library search** (dm20, only with ChromaDB): an exact title comes first, and re-indexing a changed rulebook replaces its old entries.

## 0.2.1 (2027-01-01)

### Fixed
- **Character sheets keep their text** (dm20): paragraphs in notes were flattened a little more each time a sheet was read back, and a quotation mark or backslash could make a sheet unreadable.
- **Newer character data is never overwritten** (dm20): with several sessions open, or after a `git pull`, a session could save its old copy over a newer `characters.json`.

**After updating,** restart every open session, since each one keeps running the old server until then. Then ask Claude to "regenerate all character sheets" once per campaign.

## 0.2.0 (2027-01-01)

Existing campaigns load and play as before.

### Added
- **`dnd-dm:play`**, one way in for every session: first game, new campaign, or carry on.
- **The Third Bell**, a finished adventure for one to four players (levels 1 to 3) with four ready-made characters. `scripts/play.py starter` installs it.
- **The ledger**, an MCP server and hooks. It keeps the clock, positions (with distances worked out), promises and deadlines, villains' schedules, agreed flavour, who knows what, and reactions waiting for an answer. Claude gets a brief from it before every answer.
- **The `worldkeeper` agent** writes the secret plan and moves the world between sessions, out of the player's sight.
- **Dice check:** a party message showing a roll that was never made is blocked; in solo play Claude has to put it right in the same reply. It covers checks, attacks and damage, and an old roll can't be passed off as a new one.
- **Untold scenes:** if time or the story moved and the reply says next to nothing, Claude is sent back to tell it.
- A new custom campaign opens in about a minute; the rest of the plan is written while you play the first scene.
- **Crossed posts:** an answer to a player who has just posted again is held back until the new post is read.
- **Starting the ledger in a campaign already under way:** Claude files tonight's scene, tells you what it thinks your character knows and owes so you can correct it, and `worldkeeper` files the rest from the campaign notes while you play.
- **Shared posts:** in new party campaigns, players whose characters are together read each other's posts on their page, so answers needn't repeat them. Whispers, a hidden character's posts and anything said while apart are never shown. Off in existing campaigns: `{"show_posts": true}` in `party/settings.json` turns it on for posts made from then on.
- **Long campaigns:** the brief puts what's due and what touches the scene first and says how much it left out, marks positions that haven't been updated lately, and says when nothing is moving off screen. `ledger_read` about "everything" lists the whole ledger for a tidy-up; a fact can be corrected by its id. `worldkeeper` tidies a crowded ledger when a session ends; what it takes out can still be looked up.
- `watch_party.py` waits for posts; players see "DM is listening" while it runs.
- Session start lists your campaigns.

### Changed
- The skills are about half as long. `session-start` now points to `play`.
- Creating a character takes one call and gives a full sheet with gear, spells and AC.
- Failed rolls still stand, but never leave the campaign stuck: if the story needs to get past one, it does, at a price that sticks.
- A project that opts in is picked up without reconnecting the server.
- Rules default to the bundled SRD 5.2; nothing else is downloaded.
- The party template no longer bans particular words. Add your own table's in `narration_rules.json`.
- Players' page redesigned (dm20): turn order, map, journal, private notes in place, light and dark.

### Fixed
- Spell slots for Paladin, Ranger and Warlock in the rules corrections. **Campaigns made earlier keep their own copy**; copy `templates/rulebooks/custom/srd_2024_class_progression.json` into the campaign's `rulebooks/custom/` to get it.
- In solo play Claude no longer reads your own words back to you.
- Claude no longer asks a player what someone else's character does next. The brief says who the player is, and a message that asks is caught: held back in party mode, continued in solo play. Tell Claude if you want to run a familiar or hireling yourself.
- People in the story keep their pronouns: the ledger holds them, taken from the campaign's NPC records where those are clear.
- Expertise given in a feature's description is counted.
- A character at 0 HP keeps their turn for Death Saves (dm20).
- After dm20 reconnects mid-session, Claude has to load the campaign again before changing anything, so changes can't land in the wrong one.
