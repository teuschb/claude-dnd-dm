# claude-dnd-dm

A Claude Code plugin that runs D&D 5e (SRD 2024) with **Claude as the Dungeon Master**: solo in chat, or with friends playing from their phones.

```
/plugin marketplace add teuschb/claude-dnd-dm
/plugin install dnd-dm@claude-dnd-dm
```

Then say **"let's play D&D"**. Pick a ready-made character and you're in the first scene in under a minute.

> The bell in the harbour tower strikes three. You've been in Marrow Quay long enough to know the watch only ever strikes two.

## What you get

- **A game that starts.** *The Third Bell*, a finished adventure for one to four players (levels 1 to 3, three or four hours), with four characters ready to play. Or build your own campaign in a ten-minute chat.
- **Real dice.** Every roll comes from a dice server, and a hook compares the die results in a message with what was really rolled (it catches slips and inventions; it isn't proof against everything). Failures stand.
- **A DM who keeps track.** A ledger holds the clock, where everyone is, promises and deadlines, agreed flavour, who knows what, and what the villains are up to. It is handed back to Claude before every answer, so the courier you hired turns up when they said they would, and the villain moves whether or not you're watching.
- **A page for each player** (Party Mode): the story, a live map with distances, whose turn it is, their sheet, a journal of goals and promises, and private notes with the DM. In new campaigns players who are together also read each other's posts; whispers stay private.
- **Open rules only.** Everything is original or from the SRD 5.2.

## Install

You need [Claude Code](https://claude.com/claude-code), `python3` (3.9 or later) and [uv](https://docs.astral.sh/uv/) (`brew install uv`, or see their site). From a shell, instead of the commands above:

```
claude plugin marketplace add teuschb/claude-dnd-dm
claude plugin install dnd-dm@claude-dnd-dm --scope project
```

Project scope keeps the plugin out of your other projects.

**The first start is slow.** It builds the game servers, which can take a minute, and Claude Code waits only 30 seconds for a server. Warm the cache once after installing: `<plugin root>/bin/dm20 --prewarm` (`claude plugin details dnd-dm` shows the plugin root). If a server still times out, run `/mcp` and Reconnect; a new session may skip it for about 15 minutes after a timeout.

**Fewer interruptions.** Claude Code asks before each new kind of tool call. Choose "don't ask again" for the plugin's tools the first time, or add them to the project's `.claude/settings.json`:

```json
{ "permissions": { "allow": ["mcp__plugin_dnd-dm_dm20-protocol", "mcp__plugin_dnd-dm_d20-mcp", "mcp__plugin_dnd-dm_ledger"] } }
```

## Playing

- **Solo:** talk in the chat. "Continue the campaign" picks up where you left off. The secret plan is written and changed by a separate agent, so spoilers stay out of your view; the files are on your disk, so don't open `CAMPAIGN_ARC.md` or `ledger.json`.
- **With friends:** say who is playing. Claude starts a small web server and prints a private link and QR code for each player. On your Wi-Fi the links just work; for phones elsewhere, expose port 8080 (for example `tailscale funnel --bg 8080`). Then say *"keep answering for two hours"*. Players can turn on notifications in the Journal tab.
- **What a session uses:** each answer resends the conversation, so long sessions cost more per answer. Start a fresh session (`/clear`) now and then; nothing is lost, because the game is on disk. Sonnet runs the table well. In Party Mode a quiet table costs nothing: a background watcher waits for posts. To cap how large a session grows, put `"autoCompactWindow": 200000` in `.claude/settings.json`.

Party Mode runs only while your Claude Code session is open. It suits an evening together, or posts over a few days while the session stays up.

## Where your campaigns live

The **data dir**, default `<project>/dnd/`. To use another folder, create `.claude/dnd-dm.json` in the project:

```json
{ "data_dir": "rpg/dnd" }
```

(relative to the project root, or an absolute path). The data dir holds `campaigns/`, `events/` (dm20's own storage), a seeded copy of the SRD cache in `rulebook_cache/`, and an optional `reference/` folder for local overrides of the rules reference files. **Opt-in.** A project is a D&D project only if `.claude/dnd-dm.json` exists or `<data dir>/campaigns` already exists. In any other project the plugin creates nothing (no `dnd/` folder, no `.gitignore`, no cache) and prints nothing at session start; dm20 runs against throwaway storage in the plugin's data directory. Starting a game opts the project in, and the game server follows without a restart. A bare, unrelated `dnd/` folder is left alone.

## What's in the plugin

```
plugin/
  skills/       play (the front door), dm (running the table), party-mode, new-campaign, session-end, level-up, rules
  agents/       worldkeeper: writes the secret plan and moves the world, out of the player's sight
  adventures/   The Third Bell, ready to copy into a project
  bin/dm20      starts the game server on your data dir (pinned commit, SRD rules only)
  scripts/      the ledger (ledger_core, ledger_server), hooks, play.py, watch_party.py
  hooks/        hooks.json
  reference/    monsters, magic items and player options, generated from the SRD
  templates/    files for a new campaign, rules corrections, gitignores
  rulebook_cache/   SRD 5.2 data, so lookups work offline
tools/          build_starter.py (rebuilds the adventure), playtest/ (simulated games and blind judges); maintainers
tests/          hooks, ledger, starter, and a real server load
```

Three servers do the bookkeeping: **[dm20-protocol](https://github.com/teuschb/dm20-protocol)** (a fork of [BNDYH/dm20-protocol](https://github.com/BNDYH/dm20-protocol): campaigns, characters, combat, rules, Party Mode), **[d20-mcp](https://github.com/saidsurucu/d20-mcp)** (dice), and the plugin's own **ledger**.

**What the hooks do** (only in projects with D&D in them):

| When | What |
|---|---|
| Session start | lists your campaigns and the few rules that always hold |
| Before each answer | hands Claude the brief: what is owed now, where everyone is, what is on file about who's here |
| Before a message to players | blocks it if it shows a roll that wasn't made, a DC, an internal id or a word your table banned; if a fight message leaves out positions; or if it doesn't open with what the player did |
| Before answering a player's post | holds it if that player has posted again meanwhile, so nobody is made to do what they'd already changed their mind about |
| Before damage or a turn change | blocks it while a player still owes an answer about a reaction |
| When an answer ends | sends Claude back if the story moved but the scene was never told |
| Before changing a campaign | blocks it until this session has loaded one, so two sessions can't mix up games |
| Before `git push` | asks first if campaign data would become public |

A campaign from an older version has no ledger and plays as before; ask Claude to start one. It files the scene, tells you what it thinks your character knows and owes so you can correct it, and fills in the rest from the campaign notes while you play.

## Scope: SRD-only

Everything in this repo is either original work or material from the System Reference Document 5.2 (SRD 5.2), used under Creative Commons Attribution 4.0. The verified scope is in `AUDIT.md`: 9 species, 12 classes with 1 subclass each, 4 backgrounds, 17 feats, 339 spells, 341 monsters, 262 magic items.

**Not included:** Player's Handbook or Monster Manual content beyond SRD 5.2. That means no additional subclasses, backgrounds, feats, or spells from the full PHB, and no Product Identity monsters or items beyond the SRD (for example, no Beholder or Mind Flayer stat blocks, no Wand of Orcus, and the SRD's renamed items are used where the SRD renames them). If it is not in SRD 5.2, it is not in this repo.

Players who own other books can add content to **their own** campaign through custom overlays; the `dnd-dm:rules` skill explains the format. That content is for private use and must not go in a public repo. The plugin ships none of it.

This work is not affiliated with, endorsed by, or sponsored by Wizards of the Coast LLC.

## Saving your campaigns (and keeping spoilers private)

Everything Claude creates for a campaign (characters, the DM's secret arc and other spoilers, session notes) lands in the data dir. When the plugin first creates the data dir it writes a `.gitignore` that **ignores `campaigns/` and `events/` by default**: pushing your project can't publish your game, but your campaign isn't backed up until you choose how.

After your first session, Claude offers to set up saving:

1. **A separate private repo for campaign data** (recommended). It lives outside the project and is linked in, so game data and project stay apart.
2. **Your project's own repo, private**, with or without the campaign data in it. A GitHub *fork* of a public repo is always public, so Claude creates a new private repo instead of forking.
3. **Public**, if you really want it. Claude spells out what anyone could read (including your players), and asks once more before anything goes up.

Backup matters if your disk dies, or if you want to run the DM from more than one machine. Multiplayer doesn't need git: players connect to your machine through their links. The player-link secrets in each campaign's `party/` folder are never committed, whichever option you pick.

The guard hook (`plugin/scripts/guard_campaign_privacy.py`) asks for your approval before Claude pushes campaign data to a public repo or makes such a repo public, unless you already chose public in step 3. It checks the repo the data dir sits in and, if `campaigns` or `events` is a symlink to a separate repo, that repo.

## Upgrading from the clone-the-repo version

Earlier versions were a project folder you cloned and worked inside (`rpg/dnd/...`, a root `CLAUDE.md`, `.mcp.json` and `.claude/settings.json`). To move over:

1. Install the plugin in the project you play from (above).
2. Move your existing `rpg/dnd/campaigns` and `rpg/dnd/events` into the project's data dir (`dnd/` by default), or keep them where they are and add `.claude/dnd-dm.json` with `{"data_dir": "rpg/dnd"}`.
3. Remove the old project-style entry points (the old `.mcp.json` dm20/d20 entries and the D&D hooks in `.claude/settings.json`); otherwise two dm20 servers write to the same storage.
4. Campaign files that point to `../../DM_CORE.md` or `rpg/dnd/...` paths should now name the `dnd-dm:dm` skill (DM_CORE.md is bundled in it). Tool names change to the plugin-namespaced form above.

`docs/MIGRATION_MAP.md` lists where each section of the old instruction files went.

## Tests

```bash
python3 -m unittest discover -s tests -v                       # everything (the dm20 load needs uvx)
DND_DM_SKIP_DM20=1 python3 -m unittest discover -s tests -v    # hooks only, no network, about 25 seconds
```

Every test copies `tests/fixtures/project` (one campaign, "Fixture Keep", with two PCs) into a temp dir, so no real campaign is ever read or written. They cover the hooks, the ledger, the starter adventure, the watcher, the `hooks.json` matchers, and a real dm20 run through `bin/dm20`. GitHub Actions runs the hook tests on Python 3.9 and 3.13, and the dm20 load in a separate job.

The fixture campaign is written by the pinned dm20 itself. After bumping the pin in `plugin/bin/dm20`, regenerate it with `python3 tests/fixtures/make_fixture.py` and commit the result.

## Credits and licenses

- dm20-protocol is MIT-licensed; this setup uses a fork with Party Mode fixes.
- The original DM workflow, templates, and hooks in this repo are Ben Teusch's own work, MIT-licensed (see `LICENSE`).
- This work includes material from the System Reference Document 5.2 ("SRD 5.2") by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
