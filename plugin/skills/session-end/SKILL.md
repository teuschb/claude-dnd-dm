---
name: session-end
description: End a D&D session well - close on a hook, write the session note as story, update quests and the ledger, level up if due, log fights and feedback, archive the party feed, and offer a debrief. Use for "end the session", "wrap up", "save the session", or at a natural stopping point.
---

# Session end

Call it yourself at a natural stop, on an unanswered question rather than after everything is tidy.

1. `add_session_note`: a title and a few paragraphs of real story, loot included. It is the only lasting record, so write it to be retold.
2. `ledger_read` about "everything" (over about twenty threads or sixty facts, start the `worldkeeper` agent with "tidy the ledger" and the campaign folder, in the background, once your own update is saved), then `ledger_update`: close the threads that are settled (`done`), set `who` to where everyone was standing in the last scene and what they held, refresh `recap` (two to five player-safe sentences), and correct anything out of date. `update_quest` for each quest touched, and `game_state.notes` in under 600 characters: where everyone is and what's open.
3. **Level up** if due: every session at levels 1 to 3, then about once per finished mission (`dnd-dm:level-up`).
4. Fights go in `ENCOUNTER_LOG.md` with a verdict; anything the players said they liked or didn't goes in `PLAYER_FEEDBACK.md`.
5. Offer a short debrief: which rolls turned the story, and what they want more or less of. Every second session or so, ask the three check-in questions in `PLAYER_FEEDBACK.md`.
6. Hand the off-screen turn to the `worldkeeper` agent ("take the off-screen turn since last session"), so the next session opens on something that moved.
7. First session, and `git config dnd.campaignStorage` is unset: say the campaign isn't backed up yet and offer `dnd-dm:new-campaign`, "Saving campaigns".

**Party Mode**, at a session boundary: `stop_party_mode`, close the tunnel, stop the watcher, then archive the feed from the campaign folder: `mkdir -p party/sessions/session_NN && mv party/responses.jsonl party/actions.jsonl party/sessions/session_NN/`.

Never edit `sessions/*.json` or `characters.json` by hand while the campaign is loaded.
