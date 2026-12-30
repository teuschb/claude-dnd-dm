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
TOTAL_RE = re.compile(r"(?<!passive )" + _LABEL + r"(?:\s+(?:check|save|roll))?\**\s*:\s*\**(\d{1,2})\b(?!\s*(?:[+\u2212/-]\s*\d|\(|ft|feet|gp|d\d|hp|\d))", re.I)
NATURAL_RE = re.compile(r"\b(?:natural|nat)\s+(20|twenty|1|one)\b", re.I)
TO_HIT_RE = re.compile(r"\b(\d{1,2})\**\s+to hit\b", re.I)
ASIDE_RE = re.compile(r"(?<=\d)\**\s*\([^()=\n]*[^()=\n\d+\s\u2212-][^()=\n]*\)(?=\s*[+\u2212=-])")  # "11 (other die 6) - 1", "+ 2 (Guidance) ="
DAMAGE_RE = re.compile(r"\bdamage\b(?: roll)?\**\s*:\s*\**(\d{1,3})((?:\s*[+\u2212-]\s*\d{1,2})*)(?:\s*=\s*\**(\d{1,3}))?\b", re.I)
HURT_RE = re.compile(r"\b(?:takes?|loses?|suffers?)\s+\**\d+|\bHP\b[^\n.]{0,12}\d+\s*(?:/|of|\u2192|->)|\b(?:drops?|falls?|down) to 0\b", re.I)
UNTOLD_WORDS = 12  # a reply shorter than this, after the world moved, means the scene was never told
ASK_TOOLS = {"party_resolve_action", "party_push"}
PARTY_IDLE = 30 * 60  # seconds without a post or a watcher before a party campaign counts as solo again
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
    """Is a Party Mode table running now? Last week's queue file doesn't make tonight's solo game one."""
    for name in ("dm_watching", "actions.jsonl", "responses.jsonl"):
        try:
            if time.time() - (campaign / "party" / name).stat().st_mtime < PARTY_IDLE:
                return True
        except OSError:
            continue
    return False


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


class Rolls:
    """What the dice server really returned lately: (faces, modifiers, total) for each roll."""

    def __init__(self, outputs: list[str]):
        self.rolls: list[tuple[set[int], int, int]] = []
        self.groups: set[int] = set()   # each set of damage dice added up
        for out in outputs:
            for m in re.finditer(r"([^`{}]*)=\s*`(-?\d+)`", out):
                left = m.group(1).rsplit('"', 1)[-1]
                faces: set[int] = set()
                for dice, group in re.findall(r"(\d*d\d+\w*)\s*\(([^)]*)\)", left):
                    if "d20" in dice:
                        faces.update(int(n) for n in re.findall(r"\d+", group))
                    else:
                        self.groups.add(sum(int(n) for n in re.findall(r"\d+", re.sub(r"~~.*?~~", "", group))))
                bonus = sum(int(n) * (1 if sign == "+" else -1)
                            for sign, n in re.findall(r"([+-])\s*(\d+)(?!\d*d)", re.sub(r"\([^)]*\)", "", left)))
                self.rolls.append((faces, bonus, int(m.group(2))))
        self.totals = {t for _, _, t in self.rolls}
        self.faces = set().union(*(f for f, _, _ in self.rolls)) if self.rolls else set()

    def made(self, die: int, mods: int, total: int) -> bool:
        """This die with this total; or the kept die with a bonus added afterwards (Guidance, Bardic Inspiration)."""
        return any(die in faces and (total == t or die == t - bonus and (bonus == 0 or 1 <= mods - bonus <= 12))
                   for faces, bonus, t in self.rolls)


    def damage(self, first: int, total: int) -> bool:
        """A damage figure: a roll's total, one group of its dice, or either halved or doubled."""
        made = self.totals | {t - b for _, b, t in self.rolls} | self.groups
        return bool({first, total} & made) or total * 2 in made or total * 2 + 1 in made or total % 2 == 0 and total // 2 in made


def rolled(payload: dict, last: int = 60, since: float = 0) -> Rolls:
    try:
        lines = roll_log(payload).read_text(encoding="utf-8").splitlines()[-last:]
    except OSError:
        lines = []
    rows = [json.loads(line) for line in lines]
    return Rolls([str(row.get("out", "")).replace('\\"', '"') for row in rows if row.get("at", 0) >= since])


def note_time(led: dict) -> None:
    led["asked"] = (led.get("asked") or [])[-11:] + [time.time()]


def recent(led: dict, party: bool) -> float:
    """Rolls older than this don't belong in a message now: the last two exchanges, or the last eight posts at a party table.
    While a reaction is held, an older roll may still be waiting to land."""
    asked = led.get("asked") or []
    back = 8 if party else 2
    return asked[-back] if len(asked) >= back and not led.get("holds") else 0


def dice_problems(text: str, rolls: Rolls | None) -> list[str]:
    """Sums that are wrong, or d20 results the dice server never gave. Only looks at labelled d20 rolls."""
    text = ASIDE_RE.sub("", text or "")
    found = [(int(m.group(1)), m.group(2), int(m.group(3))) for m in SUM_RE.finditer(text)]
    found += [(int(m.group(2)), m.group(3), int(m.group(1))) for m in PAREN_RE.finditer(text)]
    out = []
    for die, mods, total in found:
        if die > 20:
            continue  # damage or hit points, not a d20
        shown = f"{die}{mods.rstrip()} = {total}"
        add = sum(int(n) * (1 if sign == "+" else -1) for sign, n in re.findall(r"([+\u2212-])\s*(\d+)", mods))
        if die + add != total:
            out.append(f"'{shown}' doesn't add up (it is {die + add})")
        elif rolls is not None and not rolls.made(die, add, total):
            out.append(f"'{shown}' isn't a result the dice server gave this session")
    if rolls is not None:
        for m in TOTAL_RE.finditer(text):
            n = int(m.group(1))
            if n not in rolls.totals and n not in rolls.faces:
                out.append(f"'{m.group(0).strip('* ')}' isn't a result the dice server gave this session")
        for m in TO_HIT_RE.finditer(text):
            if int(m.group(1)) not in rolls.totals | rolls.faces:
                out.append(f"'{m.group(0)}' isn't a result the dice server gave this session")
        for m in DAMAGE_RE.finditer(text):
            first = int(m.group(1))
            adds = [int(n) * (1 if sign == "+" else -1) for sign, n in re.findall(r"([+\u2212-])\s*(\d+)", m.group(2))]
            total = int(m.group(3)) if m.group(3) else first + sum(adds)
            if first + sum(adds) != total:
                out.append(f"'{m.group(0).strip('* ')}' doesn't add up (it is {first + sum(adds)})")
            elif not rolls.damage(first, total):
                out.append(f"'{m.group(0).strip('* ')}' isn't a result the dice server gave this session")
        for m in NATURAL_RE.finditer(text):
            if (20 if m.group(1).lower() in ("20", "twenty") else 1) not in rolls.faces:
                out.append(f"'{m.group(0)}' wasn't on any d20 rolled this session")
    return out


# -------------------------------------------------------------------- modes

def world_mark(led: dict) -> str:
    """Changes when something happened in the story: time, place, a fact, a move forward."""
    return json.dumps([led.get("now"), (led.get("scene") or {}).get("place"), len(led.get("facts") or []),
                       (led.get("meter") or {}).get("moved")], default=str)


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
        led["mark"] = world_mark(led)
        note_time(led)
        core.save(camp, led)
    print("TABLE LEDGER (for the DM only; never quote or mention it. If the message below is table talk, just answer it.)\n" + out)
    return 0


def posts(camp: Path) -> dict[str, dict]:
    """Party posts by id in the order they were sent, each with its latest status."""
    found: dict[str, dict] = {}
    try:
        lines = (camp / "party" / "actions.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return found
    for line in lines:
        try:
            rec = json.loads(line)
            found[rec["id"]] = {**found.get(rec["id"], {}), **rec}
        except (ValueError, KeyError, TypeError):
            continue
    return found


def crossed(payload: dict) -> int:
    """Someone being answered has posted again: the answer in hand is to the wrong post."""
    camp, given = session_campaign(payload), payload.get("tool_input") or {}
    if not camp:
        return 0
    led = core.load(camp) if core.exists(camp) else None
    if led is None:
        return 0
    known, chars = posts(camp), core.characters(camp)
    told = given.get("private_messages")
    if isinstance(told, str):
        try:
            told = json.loads(told)
        except ValueError:
            told = {}
    people = set(told) if isinstance(told, dict) else set()
    now = known.get(given.get("action_id") or "")
    if now and (given.get("narrative") or people):
        people.add(now.get("player_id"))
    said = set(core.words(given.get("narrative") or ""))   # anyone the message speaks of, too: they may have acted already
    ids = {c.get("id") for n, c in chars.items() if n in people or core.mentions(n, said)} | people
    asked = led.setdefault("crossed", [])
    new = [r for r in known.values() if r.get("status") == "pending" and r.get("player_id") in ids and r["id"] not in asked]
    if not new:
        return 0
    with core.locked(camp):
        led = core.load(camp)
        led["crossed"] = (led.get("crossed") or [])[-50:] + [r["id"] for r in new]
        core.save(camp, led)
    names = {c.get("id"): core.short(n) for n, c in chars.items()}
    sys.stderr.write("Not sent: " + "; ".join(f'{names.get(r["player_id"], "a player")} has posted again: "{str(r.get("text", ""))[:300]}"' for r in new)
                     + ". Pop it and answer what they want now, in one message with this. Where the two differ, the newest wins: whatever the older post started and nobody "
                     "has been told yet didn't happen. If it changes nothing, send this again as it is.\n")
    return 2


def told_whom(camp: Path, action: dict) -> str:
    """At a table where posts are shared: who has read this one, so the answer repeats it only for those who haven't."""
    try:
        on = json.loads((camp / "party" / "settings.json").read_text(encoding="utf-8")).get("show_posts") is True
    except (OSError, ValueError, AttributeError):
        on = False
    names = {c.get("id"): core.short(n) for n, c in core.characters(camp).items() if c.get("id") != action.get("player_id")}
    if not on or not names or action.get("private"):
        return ""
    seen = set(action.get("seen_by") or [])
    missed = [n for i, n in names.items() if i not in seen]
    if not missed:
        return "\nEVERYONE HAS READ THIS POST on their page. Don't repeat it: open on what it causes, naming whose it is."
    return ("\nNOT EVERYONE HAS READ THIS POST: " + ", ".join(missed) + (" wasn't" if len(missed) == 1 else " weren't") +
            " there. If they should know of it, the story has to tell them.")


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
        note_time(led)
        out = core.brief(led, camp, action.get("text", ""), party=True)
        earlier = [r for r in posts(camp).values() if r.get("status") == "processing" and r.get("player_id") == action.get("player_id")
                   and r["id"] != action.get("id")]
        if earlier:
            out += ("\nCROSSED POSTS: this is " + core.short(who or "the same player") + "'s newest; you haven't answered \"" +
                    "\", \"".join(str(r.get("text", ""))[:160] for r in earlier[-3:]) + "\". Give one answer to where they've got to now; "
                    "where the posts differ, the newest wins. If an older one asked something or was a whisper, answer that part (privately, for a "
                    "whisper). Then resolve the older ones blank.")
        out += told_whom(camp, action)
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


def _names(pc: str, text: str, pcs) -> bool:
    """Is this character meant? Their full name, or any part of it no other character shares."""
    ws = set(core.words(text))
    others = set().union(*(core.name_keys(o) for o in pcs if o != pc)) if len(pcs) > 1 else set()
    return set(core.words(pc)) <= ws or bool((core.name_keys(pc) - others) & ws)


def held(payload: dict) -> int:
    camp = session_campaign(payload)
    if not camp or not core.exists(camp):
        return 0
    tool, given = guard.short_name(payload.get("tool_name", "")), payload.get("tool_input") or {}
    holds = core.load(camp)["holds"]
    if not holds or tool not in HP_TOOLS | ASK_TOOLS:
        return 0
    pcs = core.characters(camp)
    if tool in ASK_TOOLS:   # asking the player is the point; telling the table what it cost them is not
        for h in holds:
            for text in [given.get("narrative") or ""] + narration.private_texts(given):
                for line in re.split(r"(?<=[.!?])\s+|\n", text):
                    if HURT_RE.search(line) and not line.rstrip().endswith("?") and _names(h["pc"], line, pcs) \
                            and not re.search(r"\b(?:if|unless|would|will|or)\b", line, re.I):
                        sys.stderr.write(f"Blocked {tool}: it tells the table what happened to {core.short(h['pc'])}, whose reaction ({h['id']}: "
                                         f"{h.get('reaction') or 'reaction'}) is still open. Ask, with the bare total, and leave the outcome out "
                                         "until they answer.\n")
                        return 2
        return 0
    given = {k: v for k, v in given.items() if k not in ("attacker", "source", "caster", "attacker_name", "actor")}
    blob = json.dumps(given)
    if tool == "update_character" and not re.search(r"hit_points|temporary|conditions|death_save|hp", blob):
        return 0
    if tool not in ("next_turn", "end_combat"):
        target = blob + " " + " ".join(n for n, c in pcs.items() if c.get("id") and c["id"] in blob)
        holds = [h for h in holds if _names(h["pc"], target, pcs)]
    if not holds:
        return 0
    h = holds[0]
    sys.stderr.write(f"Blocked {tool}: {core.short(h['pc'])} still has a reaction open ({h['id']}: {h.get('reaction') or 'reaction'} against "
                     f"{h['trigger']}). Ask the player if you haven't, and wait, however long it takes. When they answer: ledger_update "
                     f"release={{\"id\": \"{h['id']}\", \"used\": true or false, \"answer\": \"...\"}}, then apply the result.\n")
    return 2


_ASKED = [
    re.compile(r"\bwhat\s+(?:does|do|will)\s+([^?.!\n]{2,60}?)\s+(?:do|say|try)(?:\s+(?:next|now|first|instead|then|about it))?\s*\?", re.I),
    re.compile(r"(?:^|[.!?\n]\s*)([A-Z][^,:.!?\n]{1,40}?)\s*[,:]\s*(?i:what do you (?:do|say)|(?:it's |it is )?your turn|you're up|you are up)\b", re.M),
    re.compile(r"\b([A-Z][^,:.!?\n]{1,40}?)'s (?:turn|move|go)[.:,]?\s+(?i:what (?:does|will) (?:he|she|it|they) do)\b"),
]


def handed_over(text: str, led: dict, camp: Path) -> list[str]:
    """People who are the DM's to play, but whose next move the message asks the player for."""
    text = (text or "").replace("*", "").replace("_", "").replace("\u2019", "'")
    text = re.sub(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d', '""', text)   # what people in the story ask each other is fine
    pcs = core.player_characters(led, camp)
    if not pcs:
        return []
    ours = set().union(*(core.name_keys(n) for n in [*pcs, *(led.get("player_runs") or [])]))
    names = [n for n in dict.fromkeys([*led["who"], *core.npcs(camp), *(led.get("pronouns") or {})])
             if n not in pcs and n not in (led.get("player_runs") or [])]
    out = []
    for asked in _ASKED:
        for m in asked.finditer(text):
            said = set(core.words(m.group(1)))
            if "you" in said:
                continue
            hits = [n for n in names if (core.name_keys(n) - ours) & said]
            if asked is _ASKED[1]:   # "Corm, you're up" speaks to Corm; "It reaches for Corm, what do you do?" doesn't
                hits = [n for n in hits if said <= {*core.words(n), "and", "the", "ok", "okay", "so", "now", "then"}]
            others = set().union(*(core.name_keys(n) for n in names)) if names else set()
            if hits and not (ours - others) & said:   # "Posy Underbough" is Posy even when the player is an Underbough too
                out += [core.call(led, n) for n in hits[:1]]
    return list(dict.fromkeys(out))


def dice(payload: dict) -> int:
    given = payload.get("tool_input") or {}
    camp = session_campaign(payload)
    if not camp:
        return 0
    texts = [given.get("narrative") or ""] + narration.private_texts(given)
    asked = handed_over("\n".join(texts), core.load(camp), camp) if core.exists(camp) else []
    if asked:
        sys.stderr.write(f"Not sent: it asks a player what {' and '.join(asked)} will do, and that is yours to decide. Say what they do, then put "
                         "the choice to a player's character, and resend. (If a player has said they decide for them, save who.player_runs true "
                         "and resend.)\n")
        return 2
    if "[dice-exempt:" in (given.get("dm_notes") or "").lower():
        return 0
    since = recent(core.load(camp), True) if core.exists(camp) else 0
    bad = dice_problems("\n".join(texts), rolled(payload, since=since))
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
    if len(text.split()) < UNTOLD_WORDS and not payload.get("stop_hook_active"):
        led = core.load(camp)
        if led.get("mark") and led["mark"] != world_mark(led):
            print(json.dumps({"decision": "block", "reason":
                              "The ledger moved on this turn, but all the player can see is: \"" + text.strip() + "\". Your thinking and the "
                              "ledger are invisible to them. Write the scene now: what happened, who is there, what they see. Don't mention this check."}))
            return 0
    led = core.load(camp)
    asked = [] if payload.get("stop_hook_active") else handed_over(text, led, camp)
    if asked:
        them = " and ".join(asked)
        print(json.dumps({"decision": "block", "reason":
                          f"You asked the player what {them} will do. The player decides only for {', '.join(core.player_characters(led, camp))}; {them} "
                          f"is yours. Continue from there in a few lines: say what {them} does, then leave the player a choice of their own. Don't "
                          "repeat the scene or mention this check. (If the player has said they decide for them, save who.player_runs true with "
                          "ledger_update and reply with just: \"Your call.\")"}))
        return 0
    slips = dice_problems(text, rolled(payload, since=recent(led, False)))
    if slips and not payload.get("stop_hook_active"):
        print(json.dumps({"decision": "block", "reason":
                          "The player has just read a number that the dice didn't give: " + "; ".join(slips[:4]) + ". Put it right now, in a line or two: "
                          "if it was never rolled, roll it with d20-mcp; if it was, give the real figure; then say what that changes. Call it a "
                          "correction to the roll and don't mention this check. (If the player rolled it themselves, or it is an old roll being "
                          "recalled, reply with just: \"That roll stands.\")"}))
        return 0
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


MODES = {"prompt": prompt, "pop": pop, "campaign": campaign, "held": held, "dice": dice, "crossed": crossed, "stop": stop, "roll": roll}


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        return MODES[sys.argv[1]](payload)
    except Exception as exc:  # never stall the game on a hook bug
        print(f"ledger_hooks: skipped ({type(exc).__name__}: {exc})", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
