# DM_CORE: prep and craft

Read when preparing a fight, a quest or a location. The rules for every exchange are in `SKILL.md`. A campaign's own files win.

## Building a fight

- Real difficulty: `build_encounter_tool` as a first check (it uses 2014 budgets; cross-check CR in `SRD_2024_MONSTERS.md`). Default `hard` for a party, `medium` for one character without an ally or an escape. After the fight, log the verdict in `ENCOUNTER_LOG.md` and adjust.
- Two or three pieces of terrain someone can *use*: a winch, a slick stair, a lamp over oil.
- Each enemy side has a goal other than "kill", a tactic, and a point where it runs, begs or changes its mind.
- Whatever talk or stealth could achieve instead must cost something comparable.
- Only a melee hit that drops a creature to 0 HP can knock it out instead of killing it.

## Quests and jobs

- Why now, a face (want, flaw, secret), a reward that isn't only gold, and a tone of its own. Reward signals danger: 5 gp is easy, 60 gp can hurt.
- At least two of talk, danger and discovery. Force, cunning and words are equally good ways through; none of them skips it.
- Tie it to a live thread or to someone's backstory.

## People and places

- An NPC who becomes more than a name gets `create_npc` before the scene, with the hidden part in `bio`: what happened, in order; why the evidence looks the way it does; what they'd answer to the obvious questions, including "I don't remember". Once written it's fixed: reconcile forward.
- Work out a new place before describing it: exits, directions, where the evidence is. `create_location` with `notable_features`; the ledger's `map` if people will move around in it. Say again where everyone is whenever that changes.
- Traps and ambushes fire only where they are. A promise of safety covers every sensible way out.
- NPC groups act on their own schedule, as ledger `pressures`. Each step is something a player could see, hear or be told about.

## dm20 cautions

- **Never hand-edit campaign JSON while the campaign is loaded** in any running session: the next save overwrites it. Use `update_character` (`subclass`, `spell_slots`, `add_features`). If a raw edit is unavoidable, stop every session that loaded it, edit, then `load_campaign`.
- `create_character` applies species, class, background, equipment and AC, and prints `STILL OPEN` for anything it couldn't decide: settle those before play. Check `level_up_character` output against `SRD_2024_PLAYER_OPTIONS.md`.
- `game_state.notes` is one short "where we are" (about 600 characters); it is overwritten each time. Durable history goes in `add_session_note`.
- `get_class_info` doesn't show feature text; use `SRD_2024_PLAYER_OPTIONS.md` (`dnd-dm:rules`).
