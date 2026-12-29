#!/usr/bin/env python3
"""The table ledger: what a human DM keeps on the pad behind the screen.

dm20 holds the sheets, the NPC records and the quests. The ledger holds the part of
the game that changes every exchange and that a language model loses track of:

  scene      where and when we are, and the open question this scene will answer
  who        where everybody is, in words and (optionally) on a grid; distances are computed
  threads    promises, debts, leads, goals and threats, with due times
  pressures  what villains and events do on their own schedule, one visible step at a time
  facts      what was agreed or established, filed under the names it is about
  holds      player reactions waiting for an answer
  meter      exchanges since something last changed, and since each PC last acted

One JSON file per campaign: <campaign>/ledger.json (DM only). A second file,
<campaign>/table_public.json, is a projection with only what players may see; the
Party Mode page reads it.

`brief()` is the product: a short text the hooks put in front of the DM on every
player message, with the overdue things first. Pure standard library, Python 3.9+.
"""
from __future__ import annotations

import contextlib
import json
import math
import os
import re
import tempfile
import time
import unicodedata
from pathlib import Path

LEDGER = "ledger.json"
PUBLIC = "table_public.json"
DAY = 24 * 60
STALL_AFTER = 3          # exchanges with nothing changed before the DM is told to move
SCENE_LONG = 8           # exchanges in one scene before the DM is told to close it
IDLE_PC_AFTER = 6        # exchanges (party play) before a PC is flagged as left out
BRIEF_FACTS = 10
THREAD_KINDS = ("promise", "debt", "goal", "lead", "threat")
PUBLIC_KINDS = ("promise", "debt", "goal", "lead")   # a threat stays behind the screen
FACT_KINDS = ("reskin", "knows", "doesnt_know", "said", "deal", "ruling", "detail")
SIDES = ("pc", "ally", "foe", "other")


class LedgerError(ValueError):
    """A mistake in an update, worded so the DM can fix it."""


# --------------------------------------------------------------------- time

def parse_clock(text: str) -> int:
    """'18:30', '6pm', 'dawn' -> minutes since midnight."""
    t = str(text).strip().lower()
    names = {"midnight": 0, "before dawn": 5 * 60, "dawn": 6 * 60, "sunrise": 6 * 60, "morning": 9 * 60,
             "noon": 12 * 60, "midday": 12 * 60, "afternoon": 15 * 60, "dusk": 18 * 60, "sunset": 18 * 60,
             "evening": 19 * 60, "night": 22 * 60}
    if t in names:
        return names[t]
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", t)
    if m and (m.group(2) or m.group(3)):
        h, mi = int(m.group(1)), int(m.group(2) or 0)
        if m.group(3):
            if not 1 <= h <= 12:
                raise LedgerError(f"'{text}' isn't a time of day")
            h = h % 12 + (12 if m.group(3) == "pm" else 0)
        if h < 24 and mi < 60:
            return h * 60 + mi
    raise LedgerError(f"can't read '{text}' as a time of day; use 18:30, 6pm, dawn, noon, dusk or midnight")


def parse_span(text: str) -> int:
    """'2h', '45m', '1d 6h', 'round' -> minutes (a round counts as zero)."""
    t = str(text).strip().lower().lstrip("+").strip()
    if t in ("round", "1 round", "a round", "0"):
        return 0
    total, rest = 0.0, t
    for num, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(d|h|m)[a-z]*", t):
        total += float(num) * {"d": DAY, "h": 60, "m": 1}[unit]
    rest = re.sub(r"(\d+(?:\.\d+)?)\s*(days?|d|hours?|hrs?|h|minutes?|mins?|m)\b|,|\band\b", "", t).strip()
    if rest or (total == 0 and not re.match(r"0", t)):
        raise LedgerError(f"can't read '{text}' as a length of time; use e.g. 20m, 2h, 1d 6h")
    return int(round(total))


def parse_when(value, now: int) -> int | None:
    """A due time -> absolute minutes. Accepts '+3h', 'dusk', 'day 3 18:00', {'day':3,'time':'18:00'}."""
    if value in (None, ""):
        return None
    if isinstance(value, bool):
        raise LedgerError("due must be a time, not true/false")
    if isinstance(value, dict):
        return (int(value.get("day", now // DAY + 1)) - 1) * DAY + parse_clock(value.get("time", "00:00"))
    t = str(value).strip().lower()
    t = re.sub(r"^in\s+(?=\d)", "+", t)
    if t.startswith("+") or re.fullmatch(r"(\d+(\.\d+)?\s*(days?|d|hours?|hrs?|h|minutes?|mins?|m)\b[\s,]*)+", t):
        return now + parse_span(t)
    m = re.fullmatch(r"day\s*(\d+)[,\s]*(?:at\s+)?(.*)", t)
    if m:
        return (int(m.group(1)) - 1) * DAY + (parse_clock(m.group(2)) if m.group(2) else 0)
    m = re.fullmatch(r"(tomorrow|tonight|today)[,\s]*(?:at\s+)?(.*)", t)
    if m:
        base = now // DAY + (1 if m.group(1) == "tomorrow" else 0)
        return base * DAY + parse_clock(m.group(2) or ("night" if m.group(1) == "tonight" else "morning"))
    at = now // DAY * DAY + parse_clock(re.sub(r"^(next|at)\s+", "", t))
    return at if at > now else at + DAY


def fmt_time(minutes: int) -> str:
    return f"Day {minutes // DAY + 1}, {minutes % DAY // 60:02d}:{minutes % 60:02d}"


def time_words(minutes: int) -> str:
    h = minutes % DAY / 60
    for upto, word in ((5, "deep night"), (7, "dawn"), (11.5, "morning"), (13, "midday"), (17, "afternoon"),
                       (19, "dusk"), (22, "evening"), (24.1, "night")):
        if h < upto:
            return word
    return "night"


def fmt_span(minutes: int) -> str:
    minutes = abs(int(minutes))
    d, h, m = minutes // DAY, minutes % DAY // 60, minutes % 60
    return " ".join(p for p in (f"{d}d" if d else "", f"{h}h" if h else "", f"{m}m" if m and not d else "") if p) or "0m"


# ----------------------------------------------------------------- storage

def empty() -> dict:
    return {"v": 1, "now": 8 * 60, "scene": {"place": "", "question": "", "exits": [], "began": 0}, "who": {},
            "map": None, "threads": [], "pressures": [], "facts": [], "holds": [], "stakes": {},
            "meter": {"exchange": 0, "moved_at": 0, "moved": "", "acted": {}}, "recap": "", "lint": [], "next_id": 1}


def exists(campaign: Path) -> bool:
    return (Path(campaign) / LEDGER).is_file()


def load(campaign: Path) -> dict:
    path = Path(campaign) / LEDGER
    base = empty()
    if not path.is_file():
        return base
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise LedgerError(f"{path} isn't valid JSON ({exc}); fix or move it, don't start over silently") from exc
    base.update(data)
    base["meter"] = {**empty()["meter"], **(data.get("meter") or {})}
    base["scene"] = {**empty()["scene"], **(data.get("scene") or {})}
    return base


def _write(path: Path, data: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, ensure_ascii=False)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def save(campaign: Path, led: dict) -> None:
    _write(Path(campaign) / LEDGER, led)
    _write(Path(campaign) / PUBLIC, public_view(led, campaign))


@contextlib.contextmanager
def locked(campaign: Path, timeout: float = 5.0):
    """One writer at a time: the server and the hooks both write. A lock older than 30s is stale."""
    lock = Path(campaign) / ".ledger.lock"
    deadline = time.time() + timeout
    while True:
        try:
            os.close(os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            with contextlib.suppress(OSError):
                if time.time() - lock.stat().st_mtime > 30:
                    lock.unlink()
                    continue
            if time.time() > deadline:
                raise LedgerError("the ledger is busy (another session is writing it); try again")
            time.sleep(0.03)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            lock.unlink()


# --------------------------------------------------------------- dm20 files

def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def characters(campaign: Path) -> dict[str, dict]:
    data = _read_json(Path(campaign) / "characters.json")
    return {c["name"]: c for c in data.values() if isinstance(c, dict) and c.get("name")} if isinstance(data, dict) else {}


def npcs(campaign: Path) -> dict[str, dict]:
    data = _read_json(Path(campaign) / "npcs.json")
    return {n["name"]: n for n in data.values() if isinstance(n, dict) and n.get("name")} if isinstance(data, dict) else {}


def words(text: str) -> list[str]:
    text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", re.sub(r"['\u2019]s\b", "", text))


_TITLES = {"the", "von", "van", "de", "of", "old", "captain", "mother", "father", "brother", "sister", "lord", "lady",
           "sir", "master", "mistress", "sergeant", "guard", "a", "an", "and", "first", "second", "young", "big"}


def name_keys(name: str) -> set[str]:
    ws = words(name)
    keys = {w for w in ws if len(w) >= 3 and w not in _TITLES}
    return keys or set(ws)


def mentions(name: str, text_words: set[str]) -> bool:
    return bool(name_keys(name) & text_words)


def match_name(name: str, known) -> str:
    """The already-known spelling of a name ('Teo' -> 'Teodric \"Teo\" Vane'), else the name as given."""
    known = list(known)
    low = str(name).strip().lower()
    for k in known:
        if k.lower() == low:
            return k
    ws = set(words(name))
    hits = [k for k in known if ws and ws <= set(words(k))]
    return hits[0] if len(hits) == 1 else str(name).strip()


# ------------------------------------------------------------------ geometry

def dist(a, b) -> int:
    """Feet between two grid squares, counting diagonals as 5 ft (the SRD grid rule)."""
    return 5 * int(max(abs(a[0] - b[0]), abs(a[1] - b[1])))


def distances(led: dict) -> list[str]:
    placed = {n: w for n, w in led["who"].items() if w.get("xy")}
    out = []
    for n, w in placed.items():
        if w.get("side") != "pc":
            continue
        others = sorted(((dist(w["xy"], o["xy"]), m) for m, o in placed.items() if m != n), key=lambda x: x[0])
        if others:
            out.append(f"from {call(led, n)}: " + ", ".join(f"{call(led, m)} {d} ft" for d, m in others[:8]))
    return out


def ascii_map(led: dict) -> str:
    m = led.get("map")
    if not m:
        return ""
    w, h = m["w"], m["h"]
    grid = [["." for _ in range(w)] for _ in range(h)]
    legend = []
    marks = {"wall": "#", "water": "~", "door": "+", "stairs": "=", "cover": "o", "hazard": "^", "high": "%"}
    for f in m.get("features", []):
        ch = marks.get(f.get("kind", "cover"), "o")
        for y in range(f["y"], min(h, f["y"] + f.get("h", 1))):
            for x in range(f["x"], min(w, f["x"] + f.get("w", 1))):
                grid[y][x] = ch
        if f.get("name"):
            legend.append(f"{ch} {f['name']}")
    used = set("".join(marks.values()) + ".")
    for name, who in led["who"].items():
        if not who.get("xy"):
            continue
        letters = [c for c in call(led, name).upper() if c.isalnum()] + list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
        ch = next(c for c in letters if c not in used)
        used.add(ch)
        x, y = who["xy"]
        if 0 <= x < w and 0 <= y < h:
            grid[y][x] = ch
        legend.append(f"{ch} {call(led, name)}" + (" (hidden from players)" if who.get("hidden") else ""))
    return "\n".join(" ".join(r) for r in grid) + "\n" + " | ".join(legend)


def short(name: str) -> str:
    """How the table says it: a quoted nickname, else the first name that isn't a title."""
    m = re.search(r"[\"\u201c']([^\"\u201d']{2,})[\"\u201d']", name)
    if m:
        return m.group(1)
    parts = name.split()
    if len(parts) > 1 and re.fullmatch(r"#?\d+|[A-Z]", parts[-1]):
        return name
    if len(parts) > 1 and parts[0].lower() in _TITLES:
        return name
    return parts[0] if parts else name


def call(led: dict, name: str) -> str:
    """short() for people; a foe keeps its whole name ('Drowned Hand', 'Roped sailor')."""
    return name if (led["who"].get(name) or {}).get("side") == "foe" else short(name)


# -------------------------------------------------------------------- update

def _aslist(value, field: str) -> list:
    if value in (None, ""):
        return []
    if isinstance(value, str) and value.lstrip()[:1] in "[{":
        try:
            value = json.loads(value)
        except ValueError as exc:
            raise LedgerError(f"{field}: not valid JSON ({exc})") from exc
    return value if isinstance(value, list) else [value]


def _asdict(value, field: str) -> dict:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError as exc:
            raise LedgerError(f"{field}: expected an object") from exc
    if not isinstance(value, dict):
        raise LedgerError(f"{field}: expected an object, got {type(value).__name__}")
    return value


def _new_id(led: dict, prefix: str) -> str:
    n = led["next_id"]
    led["next_id"] = n + 1
    return f"{prefix}{n}"


def _find(items: list, ref, what: str) -> dict:
    ref = str(ref).strip()
    for it in items:
        if it["id"].lower() == ref.lower() or it.get("name", "").lower() == ref.lower():
            return it
    have = ", ".join(it["id"] + (f" ({it['name']})" if it.get("name") else "") for it in items) or "none"
    raise LedgerError(f"no {what} '{ref}'. Open: {have}")


def advance(led: dict, minutes: int) -> list[str]:
    """Move the clock. Pressures whose time has come take their next step."""
    led["now"] += minutes
    fired = []
    for p in led["pressures"]:
        while p.get("every") and p.get("next") is not None and p["next"] <= led["now"] and p["at"] < len(p["steps"]):
            fired.append(_fire(led, p))
            p["next"] += p["every"]
    return fired


def _fire(led: dict, p: dict) -> str:
    step = p["steps"][p["at"]]
    p["at"] += 1
    p.setdefault("owed", []).append({"text": step, "at": led["now"]})
    last = p["at"] >= len(p["steps"])
    return f"{p['name']} step {p['at']}/{len(p['steps'])}{' (FINAL)' if last else ''}: {step}"


def update(led: dict, args: dict, campaign: Path | None = None) -> list[str]:
    """Apply one update. Returns notes for the DM. Raises LedgerError and changes nothing on a bad one."""
    notes: list[str] = []
    chars = characters(campaign) if campaign else {}
    known = list(led["who"]) + list(chars) + (list(npcs(campaign)) if campaign else [])
    known = list(dict.fromkeys(known))
    meter = led["meter"]

    if args.get("set_time"):
        old = led["now"]
        led["now"] = parse_when(args["set_time"], led["now"]) or led["now"]
        if led["now"] != old:
            for p in led["pressures"]:   # setting the clock isn't time passing: shift schedules along
                if p.get("next") is not None:
                    p["next"] += led["now"] - old
    if args.get("advance"):
        raw = str(args["advance"]).strip().lower()
        m = re.match(r"(?:until|to)\s+(.*)", raw)
        span = (parse_when(m.group(1), led["now"]) - led["now"]) if m else parse_span(raw)
        if span < 0:
            raise LedgerError("time can't run backwards; use set_time to correct the clock")
        for f in advance(led, span):
            notes.append(f"PRESSURE STEP: {f}")

    if args.get("scene"):
        s = args["scene"]
        s = _asdict(s, "scene") if not isinstance(s, str) or s.lstrip().startswith("{") else {"place": s}
        moved_place = s.get("place") and s["place"] != led["scene"].get("place")
        if moved_place or s.get("new"):
            led["scene"] = {"place": s.get("place") or led["scene"]["place"], "question": "", "exits": [],
                            "began": meter["exchange"]}
            pcs = {n: w for n, w in led["who"].items() if w.get("side") == "pc"}
            dropped = [n for n in led["who"] if n not in pcs]
            for w in pcs.values():          # new place: old squares and old spots mean nothing
                w.pop("xy", None)
                w["at"] = ""
            led["who"], led["map"] = pcs, None
            if dropped and moved_place:
                notes.append("New scene: cleared " + ", ".join(short(d) for d in dropped)
                             + " and the old positions. Place whoever is here now.")
            meter["moved_at"], meter["moved"] = meter["exchange"], f"new scene: {led['scene']['place']}"
        for key in ("question", "exits"):
            if key in s:
                led["scene"][key] = _aslist(s[key], "exits") if key == "exits" else str(s[key])

    if "map" in args and args["map"] is not None:
        led["map"] = _parse_map(_asdict(args["map"], "map")) if args["map"] else None

    for w in _aslist(args.get("who"), "who"):
        w = _asdict(w, "who")
        if not w.get("name"):
            raise LedgerError("who: each entry needs a name")
        name = match_name(w["name"], known)
        cur = led["who"].get(name, {})
        side = w.get("side") or cur.get("side") or ("pc" if name in chars else "other")
        if side not in SIDES:
            raise LedgerError(f"who: side must be one of {', '.join(SIDES)}")
        new = {**cur, "side": side}
        for key in ("at", "doing"):
            if key in w:
                new[key] = str(w[key] or "")
        if "hidden" in w:
            new["hidden"] = bool(w["hidden"])
        if w.get("xy") is not None:
            xy = _aslist(w["xy"], "xy")
            if len(xy) != 2:
                raise LedgerError(f"who: xy for {name} must be [column, row]")
            xy = [int(xy[0]), int(xy[1])]
            m = led.get("map")
            if m and not (0 <= xy[0] < m["w"] and 0 <= xy[1] < m["h"]):
                raise LedgerError(f"who: {name} at {xy} is off the {m['w']}x{m['h']} map (squares count from 0)")
            clash = [n for n, o in led["who"].items() if n != name and o.get("xy") == xy]
            if clash:
                notes.append(f"CHECK: {call(led, name)} and {call(led, clash[0])} are both on square {xy}.")
            blocked = [f for f in (m or {}).get("features", []) if f.get("kind") == "wall" and _inside(f, xy)]
            if blocked:
                notes.append(f"CHECK: {call(led, name)} is inside {blocked[0].get('name') or 'a wall'}.")
            if cur.get("xy") and cur["xy"] != xy:
                feet = dist(cur["xy"], xy)
                speed = (chars.get(name) or {}).get("speed") or 30
                over = f" That is more than a {speed} ft move: Dash or two turns?" if feet > speed else ""
                notes.append(f"{call(led, name)} moved {feet} ft.{over}")
            new["xy"] = xy
        elif "at" in w and cur.get("xy") and w["at"] != cur.get("at"):
            new.pop("xy", None)
            if led.get("map"):
                notes.append(f"{call(led, name)} has a new spot but no square; give xy to keep distances right.")
        led["who"][name] = new
        if name not in known:
            known.append(name)
    for name in _aslist(args.get("gone"), "gone"):
        key = match_name(name, led["who"])
        if led["who"].pop(key, None) is None:
            notes.append(f"'{name}' wasn't in the scene.")

    for t in _aslist(args.get("threads"), "threads"):
        t = _asdict(t, "threads")
        if t.get("id"):
            cur = _find(led["threads"], t["id"], "thread")
            for key in ("text", "dm", "who"):
                if key in t:
                    cur[key] = t[key]
            if "due" in t:
                cur["due"] = parse_when(t["due"], led["now"])
            continue
        kind = t.get("kind", "lead")
        if kind not in THREAD_KINDS:
            raise LedgerError(f"threads: kind must be one of {', '.join(THREAD_KINDS)}")
        if not t.get("text"):
            raise LedgerError("threads: each new thread needs text")
        due = parse_when(t.get("due"), led["now"])
        if kind == "promise" and due is None and not t.get("when"):
            t = {**t, "when": "the chance comes"}
            notes.append(f"CHECK: the promise '{t['text'][:60]}' has no time. If someone else has to keep it, give it a due "
                         "('+3h', 'dusk', 'day 3 18:00') or an event (when), or it will be forgotten.")
        led["threads"].append({"id": _new_id(led, "t"), "kind": kind, "text": str(t["text"]), "dm": t.get("dm", ""),
                               "who": t.get("who", ""), "due": due, "when": t.get("when", ""),
                               "public": bool(t.get("public", kind in PUBLIC_KINDS)), "since": led["now"]})
        notes.append(f"Added {kind} {led['threads'][-1]['id']}" + (f", due {fmt_time(due)}" if due is not None else "") + ".")
    for d in _aslist(args.get("done"), "done"):
        d = d if isinstance(d, dict) else {"id": d}
        t = _find(led["threads"], d.get("id", ""), "thread")
        led["threads"].remove(t)
        led.setdefault("closed", []).append({"text": t["text"], "kind": t["kind"], "how": d.get("how", ""),
                                             "public": t["public"], "at": led["now"]})
        led["closed"] = led["closed"][-40:]
        meter["moved_at"], meter["moved"] = meter["exchange"], f"closed: {t['text'][:80]}"

    for p in _aslist(args.get("pressures"), "pressures"):
        p = _asdict(p, "pressures")
        if not p.get("name") or not _aslist(p.get("steps"), "steps"):
            raise LedgerError("pressures: each needs a name and a list of steps (things the players will see happen)")
        steps = [str(s) for s in _aslist(p["steps"], "steps")]
        every = parse_span(p["every"]) if p.get("every") else None
        if every is not None and every < 1:
            raise LedgerError("pressures: every must be a length of time, e.g. 6h or 1d")
        old = next((q for q in led["pressures"] if q["name"].lower() == p["name"].lower()), None)
        if old:
            old["steps"] = old["steps"][:old["at"]] + steps
            if every:
                old["every"], old["next"] = every, led["now"] + every
            notes.append(f"Pressure {old['name']}: replaced the steps still to come.")
        else:
            first = parse_when(p.get("first"), led["now"]) or (led["now"] + every if every else None)
            led["pressures"].append({"id": _new_id(led, "p"), "name": p["name"], "steps": steps, "at": 0, "every": every,
                                     "next": first, "owed": []})
    for ref in _aslist(args.get("fire"), "fire"):
        p = _find(led["pressures"], ref, "pressure")
        if p["at"] >= len(p["steps"]):
            raise LedgerError(f"{p['name']} has no steps left; add more with pressures, or end it with drop")
        notes.append(f"PRESSURE STEP: {_fire(led, p)}")
    for ref in _aslist(args.get("shown"), "shown"):
        p = _find(led["pressures"], ref, "pressure")
        if p.get("owed"):
            step = p["owed"].pop(0)
            meter["moved_at"], meter["moved"] = meter["exchange"], step["text"][:100]
    for ref in _aslist(args.get("drop"), "drop"):
        led["pressures"].remove(_find(led["pressures"], ref, "pressure"))

    for f in _aslist(args.get("facts"), "facts"):
        f = _asdict(f, "facts")
        about = [match_name(a, known) for a in _aslist(f.get("about"), "about")]
        if not about or not f.get("text"):
            raise LedgerError("facts: each needs text and about (the names it should come back with)")
        kind = f.get("kind", "detail")
        if kind not in FACT_KINDS:
            raise LedgerError(f"facts: kind must be one of {', '.join(FACT_KINDS)}")
        if any(o["text"].strip().lower() == str(f["text"]).strip().lower() for o in led["facts"]):
            continue
        led["facts"].append({"id": _new_id(led, "f"), "about": about, "text": str(f["text"]), "kind": kind,
                             "public": bool(f.get("public", False)), "at": led["now"]})
    for ref in _aslist(args.get("forget"), "forget"):
        led["facts"].remove(_find(led["facts"], ref, "fact"))

    if args.get("stakes"):
        for pc, text in _asdict(args["stakes"], "stakes").items():
            led["stakes"][match_name(pc, known)] = str(text)

    if args.get("hold"):
        h = _asdict(args["hold"], "hold")
        if not h.get("pc") or not h.get("trigger"):
            raise LedgerError("hold: needs pc and trigger (what they may react to)")
        led["holds"].append({"id": _new_id(led, "h"), "pc": match_name(h["pc"], known), "reaction": h.get("reaction", ""),
                             "trigger": h["trigger"], "pending": h.get("pending", ""), "at": meter["exchange"]})
    if args.get("release"):
        r = args["release"]
        r = _asdict(r, "release") if not isinstance(r, str) or r.lstrip().startswith("{") else {"id": r}
        if not str(r.get("answer", "")).strip():
            raise LedgerError("release: say what the player answered (answer: 'uses Shield' / 'declines'). "
                              "Silence isn't an answer; keep holding.")
        h = _find(led["holds"], r.get("id", ""), "hold")
        led["holds"].remove(h)
        notes.append(f"Released {h['id']}: {short(h['pc'])} {r['answer']}. Now apply: {h.get('pending') or h['trigger']}")

    if args.get("recap"):
        led["recap"] = str(args["recap"])
    if args.get("moved"):
        meter["moved_at"], meter["moved"] = meter["exchange"], str(args["moved"])[:160]
    return notes


def _inside(f: dict, xy) -> bool:
    return f["x"] <= xy[0] < f["x"] + f.get("w", 1) and f["y"] <= xy[1] < f["y"] + f.get("h", 1)


def _parse_map(m: dict) -> dict:
    try:
        w, h = int(m["w"]), int(m["h"])
    except (KeyError, TypeError, ValueError) as exc:
        raise LedgerError("map: needs w and h, in 5-ft squares") from exc
    if not (2 <= w <= 40 and 2 <= h <= 40):
        raise LedgerError("map: w and h must be 2 to 40 squares")
    feats = []
    for f in _aslist(m.get("features"), "map.features"):
        f = _asdict(f, "map.features")
        try:
            g = {"name": str(f.get("name", "")), "kind": f.get("kind", "cover"), "x": int(f["x"]), "y": int(f["y"]),
                 "w": int(f.get("w", 1)), "h": int(f.get("h", 1))}
        except (KeyError, TypeError, ValueError) as exc:
            raise LedgerError("map.features: each needs x and y (and optionally w, h, name, kind)") from exc
        if g["x"] < 0 or g["y"] < 0 or g["x"] >= w or g["y"] >= h or g["w"] < 1 or g["h"] < 1:
            raise LedgerError(f"map.features: '{g['name']}' is off the {w}x{h} map")
        if f.get("hidden"):
            g["hidden"] = True
        feats.append(g)
    return {"w": w, "h": h, "features": feats}


def exchange(led: dict, pc: str | None = None) -> None:
    """A player just spoke."""
    led["meter"]["exchange"] += 1
    if pc:
        led["meter"]["acted"][pc] = led["meter"]["exchange"]


# --------------------------------------------------------------------- brief

def obligations(led: dict, campaign: Path | None = None, party: bool = False) -> list[str]:
    """What the DM owes the table, most urgent first."""
    out, now, meter = [], led["now"], led["meter"]
    for h in led["holds"]:
        out.append(f"HELD REACTION {h['id']}: {short(h['pc'])} may use {h['reaction'] or 'a reaction'} against: {_dot(h['trigger'])} "
                   f"Do not apply it or move on until they answer; then release it.")
    for p in led["pressures"]:
        for step in p.get("owed", []):
            out.append(f"SHOW NOW ({p['id']}): {_dot(step['text'])} Put it on screen in this reply, then mark shown.")
    for t in sorted((t for t in led["threads"] if t.get("due") is not None), key=lambda t: t["due"]):
        if t["due"] <= now:
            late = f"{fmt_span(now - t['due'])} late" if now - t["due"] >= 15 else "due now"
            out.append(f"OWED ({t['id']}, {late}): {t['kind']}: {_dot(t['text'])}{_dm(t)} Deliver it, or show why it failed.")
    quiet = meter["exchange"] - meter["moved_at"]
    if quiet >= STALL_AFTER and not led["holds"]:
        nxt = next((p for p in sorted(led["pressures"], key=lambda p: p.get("next") or math.inf)
                    if p["at"] < len(p["steps"]) and not p.get("owed")), None)
        how = (f"Fire {p_ref(nxt)} now ({nxt['steps'][nxt['at']]})" if nxt
               else "Cut to the next real decision, or bring a consequence to them")
        out.append(f"STALLED: {quiet} exchanges and nothing has changed. {how}. Don't ask 'what do you do?' into an empty room.")
    sc = led["scene"]
    if sc.get("place") and not sc.get("question"):
        out.append("This scene has no question. Decide what it will settle, and set scene.question.")
    elif sc.get("place") and meter["exchange"] - sc.get("began", 0) >= SCENE_LONG:
        out.append(f"This scene has run {meter['exchange'] - sc['began']} exchanges. Answer its question and cut away.")
    if campaign:
        pcs = characters(campaign)
        missing = [short(n) for n in pcs if n not in led["stakes"]]
        if missing:
            out.append(f"No personal stake on file for {', '.join(missing)}. Tie them to the main conflict (stakes).")
        if party and len(pcs) > 1:
            for n in pcs:
                idle = meter["exchange"] - meter["acted"].get(n, 0)
                if idle >= IDLE_PC_AFTER:
                    out.append(f"{short(n)} hasn't acted in {idle} exchanges. Put something only they can answer in front of them.")
    return out


def p_ref(p: dict) -> str:
    return f"{p['name']} [{p['id']}]"


def _dot(text: str) -> str:
    text = str(text).strip()
    return text if text[-1:] in ".!?" else text + "."


def _dm(t: dict) -> str:
    return f" (DM: {t['dm']})" if t.get("dm") else ""


def _clip(text: str, n: int) -> str:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "…"


def relevant_facts(led: dict, text: str = "") -> list[dict]:
    """Facts about whoever is in the scene or named in the text; newest first within the ones named."""
    ws = set(words(text))
    here = list(led["who"])
    place_words = set(words(led["scene"].get("place", "")))
    scored = []
    for i, f in enumerate(led["facts"]):
        score = 0
        for a in f["about"]:
            if mentions(a, ws):
                score = max(score, 3)
            elif a in here:
                score = max(score, 2)
            elif mentions(a, place_words):
                score = max(score, 1)
        if score:
            scored.append((-score, -i, f))
    return [f for _, _, f in sorted(scored, key=lambda s: s[:2])]


def brief(led: dict, campaign: Path | None = None, text: str = "", party: bool = False) -> str:
    """The pad behind the screen, in about 200-500 tokens."""
    L: list[str] = []
    owed = obligations(led, campaign, party)
    if owed:
        L.append("DO THIS FIRST:")
        L += [f"- {o}" for o in owed[:7]]
    sc = led["scene"]
    L.append(f"NOW: {fmt_time(led['now'])} ({time_words(led['now'])})"
             + (f" | {sc['place']}" if sc.get("place") else " | no scene set"))
    if sc.get("question"):
        L.append(f"SCENE QUESTION: {sc['question']}")
    if sc.get("exits"):
        L.append("WAYS OUT: " + "; ".join(str(e) for e in sc["exits"]))
    chars = characters(campaign) if campaign else {}
    if led["who"]:
        L.append("WHERE EVERYONE IS:")
        for n, w in led["who"].items():
            bits = [w.get("at") or ("" if w.get("xy") else "position not set")]
            if w.get("xy"):
                bits.append(f"square {w['xy'][0]},{w['xy'][1]}")
            if w.get("doing"):
                bits.append(w["doing"])
            if w.get("hidden"):
                bits.append("out of the others' sight" if w.get("side") == "pc" else "HIDDEN from players")
            c = chars.get(n)
            if c:
                cond = ", ".join(map(str, c.get("conditions") or []))
                bits.append(f"HP {c.get('hit_points_current')}/{c.get('hit_points_max')}, AC {c.get('armor_class')}"
                            + (f", {cond}" if cond else ""))
            L.append(f"- {call(led, n)} [{w.get('side')}]: " + "; ".join(b for b in bits if b))
        d = distances(led)
        if d:
            L.append("DISTANCES (computed): " + " | ".join(d))
    facts = relevant_facts(led, text)[:BRIEF_FACTS]
    if facts:
        L.append("ON FILE about who is here or named:")
        label = {"knows": "knows", "doesnt_know": "does NOT know", "reskin": "agreed flavor", "said": "said",
                 "deal": "deal", "ruling": "ruling", "detail": "fact"}
        L += [f"- {', '.join(f['about'])} ({label[f['kind']]}): {_clip(f['text'], 220)}" for f in facts]
    if campaign:
        ws = set(words(text))
        people = npcs(campaign)
        named = [n for n in people if n in led["who"] or mentions(n, ws)][:4]
        for n in named:
            bio = people[n].get("bio") or people[n].get("description") or ""
            if bio:
                L.append(f"- {n} (NPC record): {_clip(bio, 260)}")
    pend = [t for t in led["threads"] if t.get("due") is None or t["due"] > led["now"]]
    if pend:
        L.append("OPEN THREADS:")
        for t in sorted(pend, key=lambda t: (t.get("due") is None, t.get("due") or 0))[:8]:
            when = f" in {fmt_span(t['due'] - led['now'])}" if t.get("due") is not None else (f" when {t['when']}" if t.get("when") else "")
            L.append(f"- {t['id']} {t['kind']}{when}: {_clip(t['text'], 150)}{_clip(_dm(t), 150)}")
    live = [p for p in led["pressures"] if p["at"] < len(p["steps"])]
    if live:
        L.append("PRESSURES (off screen, moving anyway):")
        for p in live[:5]:
            when = f" in {fmt_span(p['next'] - led['now'])}" if p.get("next") is not None else " when you fire it"
            L.append(f"- {p_ref(p)} {p['at']}/{len(p['steps'])}, next{when}: {_clip(p['steps'][p['at']], 150)}")
    if led["stakes"]:
        L.append("STAKES: " + " | ".join(f"{short(n)}: {_clip(s, 120)}" for n, s in led["stakes"].items()))
    for note in led.get("lint") or []:
        L.append(f"LAST MESSAGE SLIPPED: {note}")
    return "\n".join(L)


def recall(led: dict, campaign: Path, about: str) -> str:
    """Everything on file that mentions a name, person, place or word."""
    ws = {w for w in words(about) if len(w) >= 3} or set(words(about))

    def hit(*texts) -> bool:
        return bool(ws & set(words(" ".join(str(t) for t in texts))))
    out = [f"- {f['id']} ({f['kind']}, {fmt_time(f['at'])}) {', '.join(f['about'])}: {f['text']}"
           for f in led["facts"] if hit(*f["about"], f["text"])]
    out += [f"- {t['id']} open {t['kind']}: {t['text']}{_dm(t)}" for t in led["threads"] if hit(t["text"], t.get("dm"), t.get("who"))]
    out += [f"- closed {t['kind']}: {t['text']} -> {t.get('how') or 'done'}" for t in led.get("closed", []) if hit(t["text"], t.get("how"))]
    for n, r in npcs(campaign).items():
        if hit(n):
            out.append(f"- NPC {n}: {_clip(r.get('description'), 200)} {_clip(r.get('bio'), 700)}")
    for r in (_read_json(Path(campaign) / "locations.json") or {}).values():
        if isinstance(r, dict) and hit(r.get("name", "")):
            out.append(f"- PLACE {r.get('name')}: {_clip(r.get('description'), 300)} "
                       f"{_clip('; '.join(map(str, r.get('notable_features') or [])), 400)}")
    for path in sorted((Path(campaign) / "sessions").glob("*.json"))[-30:]:
        summary = str((_read_json(path) or {}).get("summary", ""))
        for para in re.split(r"\n\s*\n|(?<=[.!?])\s+(?=[A-Z])", summary):
            if hit(para) and len(out) < 40:
                out.append(f"- {path.stem}: {_clip(para, 260)}")
    return "\n".join(out[:40]) or f"Nothing on file about '{about}'. If you establish something now, file it as a fact."


# --------------------------------------------------------------- public view

def public_view(led: dict, campaign: Path | None = None) -> dict:
    """Only what players may see. Anything hidden, secret or DM-only is left out by construction."""
    spots = [({"name": n, "short": call(led, n), "side": w.get("side"), "at": w.get("at", ""), "xy": w.get("xy")}, bool(w.get("hidden")))
             for n, w in led["who"].items()]
    who = [e for e, hidden in spots if not hidden]
    own = [e for e, hidden in spots if hidden and e["side"] == "pc"]  # the server shows each only to its own player
    m = led.get("map")
    if m:
        m = {"w": m["w"], "h": m["h"], "features": [{k: f[k] for k in ("name", "kind", "x", "y", "w", "h")}
                                                    for f in m["features"] if not f.get("hidden")]}
    people = {}
    for f in led["facts"]:
        if f.get("public"):
            for a in f["about"]:
                people.setdefault(a, []).append(f["text"])
    return {"v": 1, "place": led["scene"].get("place", ""), "time": time_words(led["now"]), "day": led["now"] // DAY + 1,
            "clock": f"{led['now'] % DAY // 60:02d}:{led['now'] % 60:02d}", "who": who, "own": own, "map": m,
            "threads": [{"kind": t["kind"], "text": t["text"]} for t in led["threads"] if t.get("public")],
            "closed": [{"kind": t["kind"], "text": t["text"], "how": t.get("how", "")}
                       for t in led.get("closed", []) if t.get("public")][-8:],
            "known": [{"about": a, "facts": fs[-6:]} for a, fs in people.items()], "recap": led.get("recap", "")}
