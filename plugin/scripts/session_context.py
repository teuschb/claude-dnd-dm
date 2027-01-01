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
D&D project (dnd-dm plugin). To play, start or resume anything, load the `dnd-dm:play` skill first; to run a scene, `dnd-dm:dm`.
Data dir: {data}
Plugin root: {plugin}
Whenever Claude touches the game, these hold (the skills have the rest):
- Dice are never invented. Roll with the d20-mcp tools (mcp__plugin_dnd-dm_d20-mcp__roll), never dm20's `roll_dice`. If they aren't available, say so.
- Rules content comes only from the SRD 5.2 sources (dm20 lookup, the data dir's reference/, the plugin's reference/). Never invented.
- When Claude is the DM: failures stand and cost something, but never leave the story stuck; the player decides what their character does; no DCs or secrets shown, including in tool calls and file edits they can see; a held reaction is never declined for a player.
- When the human is the DM and Claude only assists, only the first two apply.
"""

ACTIVE = """\
Call load_campaign for the campaign you are running before any dm20 tool that changes it (a hook blocks them until then). \
dm20 itself would start on {active}, the one most recently modified.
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
        try:
            import play
            found = play.lines(data)[:8]
        except Exception:
            found = []
        sys.stdout.write("Campaigns:\n" + "\n".join(found) + "\n" if found else "No campaigns yet.\n")
        sys.stdout.write(ACTIVE.format(active=f"'{active}'" if active else "no campaign"))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
