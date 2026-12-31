#!/usr/bin/env python3
"""SessionStart hook: put the always-on D&D ground rules into context.

Plain stdout from a SessionStart command hook is added to Claude's context.
Prints nothing unless the project opted in (.claude/dnd-dm.json exists, or
<data dir>/campaigns exists), so the plugin is silent in every other project.
Never fails the session: any internal error prints nothing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dnd_paths  # noqa: E402
import guard_active_campaign  # noqa: E402

RULES = """\
D&D project detected (dnd-dm plugin). For any D&D work (running a session, creating a campaign, rules, levelling, Party Mode), load the `dnd-dm:dm` skill first; it points to the other dnd-dm skills.
Data dir (campaigns live here): {data}
Plugin root: {plugin}
Ground rules (full text in the `dnd-dm:dm` skill). They apply whenever Claude is running the table. When the human is the DM and Claude only assists, the table-running rules don't apply; the dice rule still does, and so does never inventing rules content.
- Dice are never invented. Roll only with the d20-mcp `roll` tools (mcp__plugin_dnd-dm_d20-mcp__roll), never dm20's `roll_dice`. If d20-mcp is unavailable, say so before improvising or estimating a result.
- Never label content as improvised or prepared. Log every improvised NPC, place and motive in the campaign records. Never invent an outcome the dice or world state didn't produce; roll on IMPROV_TOOLKIT.md instead.
- Let it fail, but never let it stall. Failed rolls stand and are never softened afterward. If the story needs to move past that point, it does, and the failure sets a proportionate price that sticks (a lost weapon, lost money, lost time, an injury, someone angry at the party now). Anything the story doesn't depend on can simply be lost. Routine actions by competent characters just succeed. Never curate encounters toward safe or winnable outcomes.
- Announce advantage or disadvantage before rolling, and say why.
- Never reveal DCs, stakes tables or complication-die results. State what a failure would cost, in plain words, before a risky roll.
- Never auto-decline a held reaction. Keep it open however long it takes; a logged "owner OK" isn't proof it was resolved. Ask the player.
- The player drives; dice and world logic decide. Don't propose plot beats or steer toward a "good" story.
- Move the story; stop at real choices. Routine steps (travel, errands) take a sentence; end each message at the next real decision, never before or past it.
- Every odd detail reads as a lead: add a mysterious detail only if the player can act on it and it pays off. A followed lead always returns something concrete.
- At the end of each session, offer a debrief (which rolls were load-bearing, what they want more or less of).
- Rules content comes only from the SRD 5.2 sources (dm20 lookup, then the data dir's reference/ overrides, then the plugin's reference/). Never invent rules content.
"""

ACTIVE = """\
Active campaign: dm20 starts on the most recently modified campaign, which is {active} right now, \
possibly because another session touched it. Call load_campaign for the campaign you are running before \
any dm20 tool that changes campaign state; a hook blocks those tools until this session has loaded one.
"""


def main() -> None:
    payload = {}
    try:
        payload = json.load(sys.stdin)
    except Exception:
        pass
    if payload.get("source") != "compact":  # startup/resume = fresh dm20; /clear = new session_id
        guard_active_campaign.forget(payload.get("session_id"))
    root = dnd_paths.project_root(payload.get("cwd"))
    if not dnd_paths.is_dnd_project(root):
        return
    data = dnd_paths.data_dir(root)
    sys.stdout.write(RULES.format(data=data, plugin=dnd_paths.PLUGIN_ROOT))
    if payload.get("source") != "compact":
        active = guard_active_campaign.default_campaign(data)
        sys.stdout.write(ACTIVE.format(active=f"'{active}'" if active else "no campaign"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
