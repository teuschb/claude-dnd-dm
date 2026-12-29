# Playtests (maintainers)

Simulated games: a real Claude Code session is the DM with the plugin loaded, and a second model plays the player or players. They find what unit tests can't: a dull scene, a forgotten promise, a wait that's too long. They don't replace real people, and they cost real usage (a 12-turn solo game came to about $1 at API prices and a short party game about $1.50, Sonnet as DM and Haiku as players).

> **The simulated DM runs with permission prompts switched off**, so it can run any command. Use a container or a machine you don't mind. The scripts refuse to start without `--bypass`.

You need `claude` (signed in), `python3`, `uv` and `git`. Nothing here reads your own campaigns: each run gets an empty project.

```bash
cd tools/playtest
./run.sh solo work heist-new heist isolde 14 --bypass            # the files as they are now
./run.sh solo origin/main heist-old heist isolde 14 --bypass --optin   # an older version, same player
./run.sh party work party-new 8140 14 8 --bypass                 # three players on the real page
```

Results go to `$PLAYTEST_DIR` (default `$TMPDIR/dnd-playtest`), one folder per run: `transcript.md`, `events.jsonl` (everything, tool calls included), `stats.json` (seconds and cost per answer) and `run.log`.

| Then | |
|---|---|
| `python3 judge.py <run A> <run B> out.md [turns]` | four blind judges, sides swapped. Use 999 turns for a party. |
| `python3 times.py <run>` | where the seconds went, with tool errors |
| `python3 show.py <run> [full]` | what the DM did, turn by turn |
| `page/check.sh <dm20-protocol checkout>` | the players' page in a browser, 320 px wide |

**Read the transcripts yourself.** The judges are models too: good at spotting contradictions, too generous overall, and four of them agreeing on one pair of games is still one pair of games.

- `openings/` holds first messages, `personas/` the players. Most personas set traps: a promise they never mention again, a secret told to one NPC, a question about distances.
- `--optin` is for versions before 0.2.0, which don't opt a project in by themselves. A party run needs the starter adventure, so 0.1.x can't play it without a campaign prepared by hand (`--seed-project`, `--no-table`).
- `--seed-project <folder>` starts from a copy of a finished run's `project/`; use the `continue` opening to test coming back.
- `--dm20 <executable>` tests an unreleased game server instead of the pinned one.
