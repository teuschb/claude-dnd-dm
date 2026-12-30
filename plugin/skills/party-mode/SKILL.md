---
name: party-mode
description: Run a multiplayer D&D campaign where players post from their phones (dm20 Party Mode) - start and stop the server, give out private links, reach phones outside the house, answer posts as they arrive, whispers, turns, and the checks on each message. Use for "start party mode", "my friends are joining", "check now", "watch for 2 hours", "stop party mode".
---

# Party Mode

Each player gets a private link to a page with the story, a live map, their sheet and a journal. They post what they do; you answer. The rules for running the game are in `dnd-dm:dm`; this is what's different with several people. The campaign's own `DM_LOOP.md` wins where it says something else.

The server runs inside this Claude Code session. When the session ends the page stops, and nothing is lost: links stay the same and the story is on disk.

## Start

1. Load the campaign (`dnd-dm:play`, section 3).
2. `start_party_mode`. Give each player their link. A leaked link: `party_refresh_token("<character>")`.
3. **Phones outside your Wi-Fi** need a tunnel to port 8080, for example `tailscale funnel --bg 8080`. That puts the page on the public internet behind the secret links, so ask the owner first.
4. If the story hasn't begun, `party_push` the opening scene (check the queue first).
5. **Listen:** run in the background (`run_in_background: true`)
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/watch_party.py" "<campaign>"`
   It ends with `NEW_POST` as soon as someone posts, and wakes you. While it runs, players see "DM is listening". Keep exactly one running and re-arm it at the end of every pass. Don't poll.
6. Tell the owner to keep the computer awake (macOS: `caffeinate -dimsu`, lid open), and mention "Notify me when the DM replies" on the players' Journal tab once.

## Each pass

1. `party_pop_action` until the queue is empty, reading everything before answering anything. Posts from different players about the same moment get one answer. People post again while you write: answer each player's newest post, from where their character is now, and never act out an older one it replaced.
2. Resolve as in `dnd-dm:dm`, with one `ledger_update` for the pass. It also drives the players' map and journal, so keep `at` and `xy` current, and refresh `recap` when a chapter turns.
3. Send with `party_resolve_action`. When one answer covers several posts, send it on the first, and only once that has gone through resolve the others with a blank narrative.
4. Re-arm the watcher. Give the owner one line about what happened, without spoilers if they're also playing.

Act without asking for approval: people are waiting. Bring the owner only a real fork: a rule they reserved, something destructive, a player asking for them.

## What players see

- **Who has read a post?** The brief says. With shared posts, players whose characters are together read each other's on their page (whispers never): don't repeat the post, open on what it causes and name whose it was. Otherwise players can't see each other's: open with what that character just did or said, their spoken line or the action in a clause, then the result.
- Sharing is on for new party campaigns. For an older one, offer it once: it's `{"show_posts": true}` in the campaign's `party/settings.json`, and only posts made from then on are shown. Tell the players when it changes, and that Whisper is for anything the others shouldn't read.
- **Whispers:** a post sent as a whisper gets a private answer (`private_messages`, blank narrative). Start with what happens: they wrote the post, so don't read it back to them. Use the same for a rules or sheet question, for anything only one character perceives, and for a character off on their own. When they come back and tell the others, narrate it for everyone.
- Never use a private note for hints or tactics, and don't message someone who hasn't asked, except to put a decision to them that is really theirs.
- Nothing internal: no DCs, ids, stat-block names. The hooks check for some of this before sending. If one blocks a message, fix the message; if it's wrong, `[lead-exempt: why]`, `[positions-exempt: why]`, `[words-exempt: why]` or `[dice-exempt: why]` in `dm_notes`.

## Several people, slowly

- **Every message costs hours**, so each one must move: resolve all of the stated intent, and stop only where someone has a real choice. Say whose choice it is.
- **Silence is not a decision.** Never act for an absent player, set a real-time deadline, or decide a reaction for them. Readied plans fire on their trigger. An offer to another player (an Initiative swap, a hand up, "cover me") is theirs to answer too: put it to them, and carry on with whatever doesn't depend on it.
- **Share the light.** The brief names anyone left out for a while: give them a decision only they can make, or something from their past.
- **Split party:** cut between groups, and leave each on a hook. When everyone is somewhere different, the news goes in the private notes and the message to all is one line, or blank: don't fill it with their own posts read back to them. The ledger's `scene` is where most of them are; anyone elsewhere gets `who.place` (plus `hidden: true` if the others don't know), so nobody's page shows a place they haven't been.
- **Combat:** prompt one player at a time with the whole state: positions and distances, how the enemies look, what they have left. Their turn isn't over until their action is spent, so ask if it isn't. In `dm_notes`, note `reactions: none possible`, or who was asked and what they said. A reaction goes to that player privately with the bare totals and is held (`ledger_update hold`) for as long as it takes.

## Cost

Every wake-up resends the conversation. Run the loop from a fresh session, on demand; Sonnet handles it well. When a pass ends with an empty queue, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/context_size.py"`; past about 120k, tell the owner once that `/clear` and restarting the loop would be cheaper. Nothing is lost by that. Never stop a loop the owner started; they'll say.

## Stop

`stop_party_mode`; close the tunnel if you opened one (`tailscale funnel --https=443 off`, then check `tailscale funnel status`); stop the watcher. At the end of a *session*, not at every stop, follow `dnd-dm:session-end`.

Quirks and fixes: `DM_LOOP_OPS.md` in the campaign folder (master copy in `${CLAUDE_PLUGIN_ROOT}/templates/party-campaign/`).
