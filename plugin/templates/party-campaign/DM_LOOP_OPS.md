# <Campaign Name>: when something misbehaves

## Do first next session
- _(a player to ask, a sheet to fix)_

## Party Mode
- **A player's page looks stale:** reload it. The whole story comes back from `party/responses.jsonl`; nothing is lost.
- **Map or journal is wrong:** they show the ledger (`scene`, `who`, `map`, public threads and facts, `recap`). Fix the ledger and the page follows within a second or two.
- **Turn display is wrong:** it follows `start_combat`, `next_turn` and `end_combat`.
- **"DM away" while you're listening:** the watcher isn't running. Start it again (`dnd-dm:party-mode`, Start, step 5).
- **A sheet is wrong:** `update_character`. Never edit `characters.json` or any campaign JSON while dm20 is running: players won't see it and the next save overwrites it.
- **Features:** use `add_features` (with `uses_max` and `recharge` for limited ones). `add_features_and_traits` writes an older list players can't see.
- Equipping a stacked item ("Dagger" x2) moves the whole stack; add a separate single item for the off hand.
- A campaign map page of your own at `maps/index.html` is linked from the Map tab.
- iPhone notifications work only after the page is added to the Home Screen.
