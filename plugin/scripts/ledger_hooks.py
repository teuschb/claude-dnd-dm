#!/usr/bin/env python3
"""Hooks that put the ledger in front of the DM at the moment it matters (see ledger_core.py).

  prompt      UserPromptSubmit: solo play. Counts the exchange and prints the brief.
  pop         PostToolUse on party_pop_action: the same for a Party Mode post.
  campaign    PreToolUse on the ledger tools: fills in the campaign this session loaded.
  held        PreToolUse on tools that change HP, conditions or the turn: blocks while
              a player's reaction to it is still open.
  roll        PostToolUse on the d20 tools: remembers the real results.
  dice        PreToolUse on party_resolve_action / party_push: blocks a narrative that
              shows a d20 result nobody rolled, or a sum that is wrong.
  stop        Stop: solo play. The message is already on screen, so a slip (a DC shown,
              an unrolled number) is noted in the next brief instead of blocked.

Prints nothing in projects or sessions that aren't playing a campaign with a ledger.
Any internal error lets the game go on.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_narration_rules as narration  # noqa: E402
import dnd_paths  # noqa: E402
import guard_active_campaign as guard  # noqa: E402
import ledger_core as core  # noqa: E402

# Shapes DMs actually write: "Stealth check: 6 + 3 = 9", "rolled 14 + 5 = 19", "**Stealth: 25** (18 + 7)"
_LABEL = (r"\b(?:check|save|saving throw|attack|initiative|rolled|rolls?|to hit|stealth|perception|insight|deception|persuasion|"
          r"athletics|acrobatics|investigation|arcana|history|nature|religion|medicine|survival|intimidation|performance|"
          r"sleight of hand|animal handling|strength|dexterity|constitution|intelligence|wisdom|charisma)\b")
_MODS = r"((?:\s*[+\u2212-]\s*\d{1,2}(?!\d*d\d))+)"
SUM_RE = re.compile(_LABEL + r"[^()\n=]{0,40}?\(?(\d{1,2})" + _MODS + r"\s*=\s*\**(\d{1,2})\b", re.I)
PAREN_RE = re.compile(_LABEL + r"[^()\n=\d]{0,30}\**(\d{1,2})\**\s*\((\d{1,2})" + _MODS + r"\)", re.I)
HP_TOOLS = {"update_character", "bulk_update_characters", "combat_action", "apply_effect", "next_turn", "end_combat"}


def session_campaign(payload: dict) -> Path | None:
    root = dnd_paths.project_root(payload.get("cwd"))
    sid = payload.get("session_id")
    if not sid or not dnd_paths.is_dnd_project(root):
        return None
    name = guard.loaded_campaign(sid)
    path = dnd_paths.data_dir(root) / "campaigns" / name if name else None
    return path if path and path.is_dir() else None


def is_party(campaign: Path) -> bool:
    return (campaign / "party" / "actions.jsonl").is_file()


# --------------------------------------------------------------------- dice

def roll_log(payload: dict) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", payload.get("session_id") or "none")
    return guard.state_dir().parent / "rolls" / f"{safe}.jsonl"


def log_roll(payload: dict) -> None:
    path = roll_log(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": time.time(), "in": payload.get("tool_input"),
                             "out": guard.response_text(payload.get("tool_response"))[:4000]}) + "\n")


def rolled_numbers(payload: dict, last: int = 60) -> set[int] | None:
    """Every number the dice server returned lately; None when this session has rolled nothing on record."""
    try:
        lines = roll_log(payload).read_text(encoding="utf-8").splitlines()[-last:]
    except OSError:
        return None
    nums: set[int] = set()
    for line in lines:
        nums.update(int(n) for n in re.findall(r"\d+", str(json.loads(line).get("out", ""))))
    return nums


def dice_problems(text: str, rolled: set[int] | None) -> list[str]:
    """Sums that are wrong, or d20 results the dice server never gave. Only looks at labelled d20 rolls."""
    found = [(int(m.group(1)), m.group(2), int(m.group(3))) for m in SUM_RE.finditer(text or "")]
    found += [(int(m.group(2)), m.group(3), int(m.group(1))) for m in PAREN_RE.finditer(text or "")]
    out = []
    for die, mods, total in found:
        if die > 20:
            continue  # damage or hit points, not a d20
        shown = f"{die}{mods.rstrip()} = {total}"
        want = die + sum(int(n) * (1 if sign == "+" else -1) for sign, n in re.findall(r"([+\u2212-])\s*(\d+)", mods))
        if want != total:
            out.append(f"'{shown}' doesn't add up (it is {want})")
        elif rolled is not None and die not in rolled and total not in rolled:
            out.append(f"'{shown}' isn't a result the dice server gave this session")
    return out


# -------------------------------------------------------------------- modes

def prompt(payload: dict) -> int:
    camp = session_campaign(payload)
    text = payload.get("prompt") or ""
    if not camp or not core.exists(camp) or is_party(camp) or text.lstrip().startswith("/"):
        return 0
    with core.locked(camp):
        led = core.load(camp)
        pcs = list(core.characters(camp))
        core.exchange(led, pcs[0] if len(pcs) == 1 else next((p for p in pcs if core.mentions(p, set(core.words(text)))), None))
        out = core.brief(led, camp, text)
        led["lint"] = []
        core.save(camp, led)
    print("TABLE LEDGER (for the DM only; never quote or mention it. If the message below is table talk, just answer it.)\n" + out)
    return 0


def pop(payload: dict) -> int:
    camp = session_campaign(payload)
    if not camp or not core.exists(camp):
        return 0
    resp = payload.get("tool_response")
    raw = guard.response_text(resp)
    if isinstance(resp, dict):
        raw = resp.get("result") or raw
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            data = json.loads(data[0]["text"])
        if isinstance(data, dict) and isinstance(data.get("result"), str):
            data = json.loads(data["result"])
    except (ValueError, KeyError, IndexError, TypeError):
        return 0
    action = data.get("action") if isinstance(data, dict) else None
    if not action:
        return 0
    who = next((n for n, c in core.characters(camp).items() if c.get("id") == action.get("player_id") or n == action.get("player_id")), None)
    with core.locked(camp):
        led = core.load(camp)
        core.exchange(led, who)
        out = core.brief(led, camp, action.get("text", ""), party=True)
        led["lint"] = []
        core.save(camp, led)
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": "TABLE LEDGER (DM only, never send it to players)\n" + out}}))
    return 0


def campaign(payload: dict) -> int:
    given = dict(payload.get("tool_input") or {})
    camp = session_campaign(payload)
    if given.get("campaign") and (not camp or given["campaign"] == camp.name):
        return 0
    if not camp:
        sys.stderr.write("Blocked: load the campaign first (load_campaign), so the ledger goes with the right one.\n")
        return 2
    given["campaign"] = camp.name
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "updatedInput": given}}))
    return 0


def held(payload: dict) -> int:
    camp = session_campaign(payload)
    if not camp or not core.exists(camp):
        return 0
    tool, given = guard.short_name(payload.get("tool_name", "")), payload.get("tool_input") or {}
    holds = core.load(camp)["holds"]
    if not holds or tool not in HP_TOOLS:
        return 0
    blob = json.dumps(given)
    if tool == "update_character" and not re.search(r"hit_points|temporary|conditions|death_save|hp", blob):
        return 0
    if tool not in ("next_turn", "end_combat"):
        target = blob + " " + " ".join(n for n, c in core.characters(camp).items() if c.get("id") and c["id"] in blob)
        holds = [h for h in holds if core.mentions(h["pc"], set(core.words(target)))]
    if not holds:
        return 0
    h = holds[0]
    sys.stderr.write(f"Blocked {tool}: {core.short(h['pc'])} still has a reaction open ({h['id']}: {h.get('reaction') or 'reaction'} against "
                     f"{h['trigger']}). Ask the player if you haven't, and wait, however long it takes. When they answer: ledger_update "
                     f"release={{\"id\": \"{h['id']}\", \"answer\": \"...\"}}, then apply the result.\n")
    return 2


def dice(payload: dict) -> int:
    given = payload.get("tool_input") or {}
    if not session_campaign(payload) or "[dice-exempt:" in (given.get("dm_notes") or "").lower():
        return 0
    texts = [given.get("narrative") or ""] + narration.private_texts(given)
    bad = dice_problems("\n".join(texts), rolled_numbers(payload) or set())
    if not bad:
        return 0
    sys.stderr.write("Blocked by the dice check: " + "; ".join(bad) + ". Every number players see comes from a d20-mcp roll. Roll it now, or fix "
                     "the figure, and resend. (A roll the player made at home, or one from an earlier session: [dice-exempt: why] in dm_notes.)\n")
    return 2


def stop(payload: dict) -> int:
    camp = session_campaign(payload)
    text = payload.get("last_assistant_message") or ""
    if not camp or not core.exists(camp) or is_party(camp) or not text:
        return 0
    slips = dice_problems(text, rolled_numbers(payload) or set())
    if narration.DC_RE.search(text):
        slips.append("a DC was shown; players never see DCs")
    if narration.BEAT_RE.search(text):
        slips.append('"beat" was used as a stage direction; say "a moment"')
    if narration.ID_RE.search(text) or re.search(r"\b(ledger|pressure step|scene question)\b", text, re.I):
        slips.append("bookkeeping words reached the player")
    if slips:
        with core.locked(camp):
            led = core.load(camp)
            led["lint"] = slips[:4]
            core.save(camp, led)
    return 0


def roll(payload: dict) -> int:
    if dnd_paths.is_dnd_project(dnd_paths.project_root(payload.get("cwd"))):
        log_roll(payload)
    return 0


MODES = {"prompt": prompt, "pop": pop, "campaign": campaign, "held": held, "dice": dice, "stop": stop, "roll": roll}


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        return MODES[sys.argv[1]](payload)
    except Exception as exc:  # never stall the game on a hook bug
        print(f"ledger_hooks: skipped ({type(exc).__name__}: {exc})", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
