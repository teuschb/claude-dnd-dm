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
BRIEF_THREADS = 9
BRIEF_DATED = 5          # at most this many of them because of a date, so the rest of the story shows too
POSITION_OLD = 5         # exchanges after which a position is marked as old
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


SPANS = {"half an hour": 30, "short rest": 60, "a short rest": 60, "long rest": 8 * 60, "a long rest": 8 * 60, "overnight": 8 * 60,
         "all night": 8 * 60, "the night": 8 * 60, "all day": 12 * 60, "a few minutes": 5, "a couple of hours": 2 * 60}
_SPAN_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(weeks?|w|days?|d|hours?|hrs?|h|minutes?|mins?|m|rounds?|seconds?|secs?|s)(?![a-z])")


def parse_span(text: str) -> int:
    """'2h', '45m', '1d 6h', 'round' -> minutes (a round counts as zero)."""
    t = str(text).strip().lower().lstrip("+").strip()
    if t in ("round", "1 round", "a round", "0", "a moment"):
        return 0
    if t in SPANS:
        return SPANS[t]
    t = re.sub(r"\b(?:an?|one)\s+(?=day|hour|minute|week)", "1 ", re.sub(r"\bhalf an? hour\b", "30m", t))
    total, rest = 0.0, t
    for num, unit in _SPAN_RE.findall(t):
        total += float(num) * {"w": 7 * DAY, "d": DAY, "h": 60, "m": 1, "r": 0.1, "s": 0}[unit[0]]
    rest = re.sub(r",|\band\b", "", _SPAN_RE.sub("", t)).strip()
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
        at = base * DAY + parse_clock(m.group(2) or ("night" if m.group(1) == "tonight" else "morning" if m.group(1) == "tomorrow" else "dusk"))
        if m.group(1) == "tonight" and at <= now:  # it is already late: before midnight, or the small hours
            at = at + DAY if m.group(2) else (now // DAY + 1) * DAY
        return at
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


def match_name(name: str, known, first=()) -> str:
    """The already-known spelling of a name ('Teo' -> 'Teodric \"Teo\" Vane'), else the name as given.

    With ``first`` (who is on stage, the player characters), a name that fits several people is an
    error unless exactly one of those is meant; without it, it is left as written.
    """
    known = list(known)
    low = str(name).strip().lower()
    for k in known:
        if k.lower() == low:
            return k
    ws = set(words(name))
    hits = [k for k in known if ws and ws <= set(words(k))]
    if len(hits) > 1 and first:
        near = [k for k in hits if k in first]
        if len(near) > 1:
            raise LedgerError(f"'{name}' could be {' or '.join(near)}; use the full name")
        hits = near
    return hits[0] if len(hits) == 1 else str(name).strip()


# ------------------------------------------------------------------ geometry

def dist(a, b) -> int:
    """Feet between two grid squares, counting diagonals as 5 ft (the SRD grid rule)."""
    return 5 * int(max(abs(a[0] - b[0]), abs(a[1] - b[1])))


def distances(led: dict) -> list[str]:
    placed = {n: w for n, w in led["who"].items() if w.get("xy") and not elsewhere(led, w)}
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
        if not who.get("xy") or elsewhere(led, who):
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
    """short() for people; a foe, or one of two who share a first name, keeps the whole name."""
    if (led["who"].get(name) or {}).get("side") == "foe":
        return name
    nick = short(name)
    return name if any(o != name and short(o) == nick for o in led["who"]) else nick


def same_place(a: str, b: str) -> bool:
    """'Tower' and 'the tower' are one place; rewording isn't travel."""
    def key(t):
        return [w for w in words(t) if w not in ("the", "a", "an")]
    return key(a) == key(b)


def elsewhere(led: dict, w: dict) -> str:
    """Where someone is when they aren't in the scene with the rest ('' when they are)."""
    place = w.get("place") or ""
    return "" if not place or same_place(place, led["scene"].get("place", "")) else place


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


def _flag(value, field: str) -> bool:
    """A yes/no from the DM. 'false' as text means false; anything unclear is an error, never a guess."""
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in ("true", "yes", "1"):
        return True
    if text in ("false", "no", "0", "", "none"):
        return False
    raise LedgerError(f"{field} must be true or false, not '{value}'")


FIELDS = {
    "scene": ("place", "question", "exits", "new"), "who": ("name", "at", "xy", "side", "doing", "hidden", "place", "pronouns", "player_runs"),
    "threads": ("kind", "text", "dm", "due", "when", "public", "id", "who"), "done": ("id", "how"),
    "pressures": ("name", "steps", "every", "first"), "facts": ("about", "text", "kind", "public", "id"),
    "hold": ("pc", "reaction", "trigger", "pending"), "release": ("id", "used", "answer"),
}
ALIASES = {
    "who": {"pronoun": "pronouns", "position": "at", "where": "at", "square": "xy", "location": "place", "activity": "doing"},
    "threads": {"type": "kind", "deadline": "due", "description": "text", "secret": "dm", "event": "when"},
    "facts": {"type": "kind", "fact": "text", "who": "about", "names": "about"}, "done": {"outcome": "how"},
    "pressures": {"interval": "every", "start": "first"}, "hold": {"who": "pc", "name": "pc"}, "scene": {"location": "place", "name": "place"},
}


def _entry(value, field: str, notes: list[str]) -> dict:
    """One nested object: near-miss field names are put right, unknown ones are reported, nothing vanishes."""
    out = {}
    for key, v in _asdict(value, field).items():
        name = key if key in FIELDS[field] else ALIASES.get(field, {}).get(key, "")
        if not name:
            notes.append(f"CHECK: {field} has no '{key}', so that part wasn't saved. Fields: {', '.join(FIELDS[field])}.")
        elif name == key or name not in value:
            out[name] = v
    return out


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
    stage = set(led["who"]) | set(chars)
    meter = led["meter"]
    before = json.dumps(led, sort_keys=True, default=str)
    failed: list[str] = []

    def each(field: str, one) -> None:
        nonlocal meter
        """Every entry stands alone: a bad one is reported and the rest are kept."""
        for item in _aslist(args.get(field), field):
            held = json.dumps(led, default=str)
            try:
                one(item)
            except LedgerError as exc:
                led.clear()
                led.update(json.loads(held))
                meter = led["meter"]
                failed.append(str(exc))

    if args.get("set_time"):
        old = led["now"]
        led["now"] = parse_when(args["set_time"], led["now"])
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
        s = _entry(s, "scene", notes) if not isinstance(s, str) or s.lstrip().startswith("{") else {"place": s}
        fresh = _flag(s.get("new", False), "scene.new")
        moved_place = bool(s.get("place")) and not same_place(s["place"], led["scene"].get("place", ""))
        was = led["scene"].get("place", "")
        reworded = moved_place and mentions(was, set(words(s["place"])))   # 'Tower' -> 'Tower, top floor'
        if reworded and not fresh and led["map"] and any(w.get("side") == "foe" for w in led["who"].values()):
            notes.append(f"CHECK: foes are still on the map at {was}, so everyone was kept where they "
                         "are and only the name changed. If the characters really left, send the scene again with new: true.")
            moved_place = False
        if s.get("place") and not moved_place:
            led["scene"]["place"] = str(s["place"])
        if moved_place or fresh:
            apart = {n for n, w in led["who"].items() if w.get("side") == "pc" and (elsewhere(led, w) or w.get("hidden"))}
            led["scene"] = {"place": s.get("place") or led["scene"]["place"], "question": "", "exits": [],
                            "began": meter["exchange"]}
            pcs = {n: w for n, w in led["who"].items() if w.get("side") == "pc"}
            still = [n for n in apart if elsewhere(led, pcs[n])]
            dropped = [n for n in led["who"] if n not in pcs]
            for n, w in pcs.items():        # new place: old squares and old spots mean nothing
                if n in still:
                    continue
                w.pop("xy", None)
                w.pop("place", None)
                w["at"] = ""
            if len(pcs) > 1 and apart and moved_place:
                notes.append("CHECK: the scene moves everyone who has no place of their own. If only "
                             + ", ".join(short(n) for n in sorted(apart)) + " went there, set the scene back and give them who.place instead.")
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
        off = [n for n, w in led["who"].items() if led["map"] and w.get("xy")
               and not (w["xy"][0] < led["map"]["w"] and w["xy"][1] < led["map"]["h"])]
        for n in off:
            led["who"][n].pop("xy")
        if off:
            notes.append(f"CHECK: {', '.join(call(led, n) for n in off)} would be off the new map; give them a square.")

    def put(w) -> None:
        w = _entry(w, "who", notes)
        if not w.get("name"):
            raise LedgerError("who: each entry needs a name")
        name = match_name(w["name"], known, stage)
        cur = led["who"].get(name, {})
        side = w.get("side") or cur.get("side") or ("pc" if name in chars else "other")
        if side not in SIDES:
            raise LedgerError(f"who: side must be one of {', '.join(SIDES)}")
        new = {**cur, "side": side, "seen": meter["exchange"]}
        for key in ("at", "doing"):
            if key in w:
                new[key] = str(w[key] or "")
        if "hidden" in w:
            new["hidden"] = _flag(w["hidden"], "who.hidden")
        if "place" in w:
            new["place"] = str(w["place"] or "")
            if not elsewhere(led, new):
                new.pop("place")
            elif elsewhere(led, new) != elsewhere(led, cur):
                new.pop("xy", None)
        if w.get("xy") is not None:
            xy = _aslist(w["xy"], "xy")
            if len(xy) != 2:
                raise LedgerError(f"who: xy for {name} must be [column, row]")
            try:
                xy = [int(xy[0]), int(xy[1])]
            except (TypeError, ValueError) as exc:
                raise LedgerError(f"who: xy for {name} must be [column, row], two whole numbers") from exc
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
        if "player_runs" in w:
            runs = [n for n in led.get("player_runs") or [] if n != name]
            led["player_runs"] = runs + [name] if _flag(w["player_runs"], "who.player_runs") else runs
        if w.get("pronouns"):
            led.setdefault("pronouns", {})[name] = str(w["pronouns"]).strip()[:24]
        elif name not in led.setdefault("pronouns", {}) and name not in led["who"] and side in ("other", "ally") and not re.search(r"\d$", name):
            guess = pronouns_on_record(campaign, name)
            if guess:
                led["pronouns"][name] = guess
            else:
                notes.append(f"CHECK: no pronouns on file for {name}. Give who.pronouns (what you've already written, or decide now) so they don't change.")
        led["who"][name] = new
        stage.add(name)
        if name not in known:
            known.append(name)
    each("who", put)
    for name in _aslist(args.get("gone"), "gone"):
        key = match_name(name, led["who"])
        if led["who"].pop(key, None) is None:
            notes.append(f"'{name}' wasn't in the scene.")

    def thread(t) -> None:
        t = _entry(t, "threads", notes)
        if t.get("id"):
            cur = _find(led["threads"], t["id"], "thread")
            for key in ("text", "dm", "who"):
                if key in t:
                    cur[key] = t[key]
            if "due" in t:
                cur["due"] = parse_when(t["due"], led["now"])
            if "when" in t:
                cur["when"] = str(t["when"] or "")
            if "kind" in t and t["kind"] in THREAD_KINDS:
                cur["kind"] = t["kind"]
            if "public" in t:
                cur["public"] = _flag(t["public"], "threads.public")
            return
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
                               "public": _flag(t.get("public", kind in PUBLIC_KINDS), "threads.public"), "since": led["now"]})
        notes.append(f"Added {kind} {led['threads'][-1]['id']}" + (f", due {fmt_time(due)}" if due is not None else "") + ".")
    each("threads", thread)

    def done(d) -> None:
        d = _entry(d, "done", notes) if isinstance(d, dict) or str(d).lstrip().startswith("{") else {"id": d}
        t = _find(led["threads"], d.get("id", ""), "thread")
        led["threads"].remove(t)
        led.setdefault("closed", []).append({"text": t["text"], "kind": t["kind"], "how": d.get("how", ""),
                                             "public": t["public"], "at": led["now"]})
        led["closed"] = led["closed"][-40:]
        meter["moved_at"], meter["moved"] = meter["exchange"], f"closed: {t['text'][:80]}"

    each("done", done)

    def pressure(p) -> None:
        p = _entry(p, "pressures", notes)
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
    each("pressures", pressure)

    def fire(ref) -> None:
        p = _find(led["pressures"], ref, "pressure")
        if p["at"] >= len(p["steps"]):
            raise LedgerError(f"{p['name']} has no steps left; add more with pressures, or end it with drop")
        notes.append(f"PRESSURE STEP: {_fire(led, p)}")
    each("fire", fire)

    def shown(ref) -> None:
        p = _find(led["pressures"], ref, "pressure")
        if p.get("owed"):
            led["meter"]["moved_at"], led["meter"]["moved"] = led["meter"]["exchange"], p["owed"][-1]["text"][:100]
            p["owed"] = []
    each("shown", shown)
    each("drop", lambda ref: led["pressures"].remove(_find(led["pressures"], ref, "pressure")))

    def fact(f) -> None:
        f = _entry(f, "facts", notes)
        if f.get("id"):   # put an existing one right
            cur = _find(led["facts"], f["id"], "fact")
            new = dict(cur)
            if f.get("text"):
                new["text"] = str(f["text"])
            if f.get("about"):
                new["about"] = [match_name(a, known) for a in _aslist(f["about"], "about")]
            if f.get("kind") in FACT_KINDS:
                new["kind"] = f["kind"]
            if "public" in f:
                new["public"] = _flag(f["public"], "facts.public")
                if new["public"] and any(w.get("hidden") and w.get("side") != "pc" and (n in new["about"] or mentions(n, set(words(new["text"]))))
                                         for n, w in led["who"].items()):
                    raise LedgerError("facts: that one names someone the players don't know is there, so it can't be public")
            cur.update(new)
            return
        about = [match_name(a, known) for a in _aslist(f.get("about"), "about")]
        if not about or not f.get("text"):
            raise LedgerError("facts: each needs text and about (the names it should come back with)")
        kind = f.get("kind", "detail")
        if kind not in FACT_KINDS:
            raise LedgerError(f"facts: kind must be one of {', '.join(FACT_KINDS)}")
        if any(o["text"].strip().lower() == str(f["text"]).strip().lower() for o in led["facts"]):
            return
        public = _flag(f.get("public", False), "facts.public")
        unseen = [n for n, w in led["who"].items() if w.get("hidden") and w.get("side") != "pc"
                  and (n in about or mentions(n, set(words(f["text"]))))]
        if public and unseen:
            public = False
            notes.append(f"CHECK: kept from the players, because {short(unseen[0])} is hidden: '{_clip(f['text'], 60)}'.")
        led["facts"].append({"id": _new_id(led, "f"), "about": about, "text": str(f["text"]), "kind": kind,
                             "public": public, "at": led["now"]})
    each("facts", fact)

    def forget(ref) -> None:
        gone = _find(led["facts"], ref, "fact")
        led["facts"].remove(gone)
        led["forgotten"] = [*(led.get("forgotten") or []), gone][-300:]   # out of the brief, still found by ledger_read
    each("forget", forget)

    if args.get("stakes"):
        for pc, text in _asdict(args["stakes"], "stakes").items():
            led["stakes"][match_name(pc, known, set(chars) or stage)] = str(text)

    if args.get("hold"):
        h = _entry(args["hold"], "hold", notes)
        if not h.get("pc") or not h.get("trigger"):
            raise LedgerError("hold: needs pc and trigger (what they may react to)")
        led["holds"].append({"id": _new_id(led, "h"), "pc": match_name(h["pc"], known, set(chars) or stage), "reaction": h.get("reaction", ""),
                             "trigger": h["trigger"], "pending": h.get("pending", ""), "at": meter["exchange"]})
    if args.get("release"):
        r = args["release"]
        r = _entry(r, "release", notes) if not isinstance(r, str) or r.lstrip().startswith("{") else {"id": r}
        if not str(r.get("answer", "")).strip() or r.get("used") in (None, ""):
            raise LedgerError("release: needs what the player answered, in their words, and used: true (they react) or false (they "
                              "decline). No answer yet, or 'hold on'? Then don't release; keep waiting.")
        used = _flag(r["used"], "release.used")
        h = _find(led["holds"], r.get("id", ""), "hold")
        led["holds"].remove(h)
        waiting = h.get("pending") or h["trigger"]
        notes.append(f"Released {h['id']}: {short(h['pc'])} {r['answer']}. " + (
            f"They USED {h.get('reaction') or 'it'}: work out what that changes, THEN apply only what is left of: {waiting}" if used
            else f"They declined. Now apply: {waiting}"))

    if args.get("recap"):
        led["recap"] = str(args["recap"])
    if args.get("moved"):
        meter["moved_at"], meter["moved"] = meter["exchange"], str(args["moved"])[:160]
    if failed and json.dumps(led, sort_keys=True, default=str) == before:
        raise LedgerError("; ".join(failed))
    return [f"NOT SAVED: {f}. Everything else was; send just that part again." for f in failed] + notes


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
        if _flag(f.get("hidden", False), "map.features.hidden"):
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
    owed = sorted(((st["at"], p["id"], st["text"]) for p in led["pressures"] for st in p.get("owed", [])), key=lambda o: o[0])
    if owed:  # after a long skip, the newest is the scene and the rest is news
        _, pid, text = owed[-1]
        out.append(f"SHOW NOW ({pid}): {_dot(text)} Put it on screen in this reply, then mark shown.")
        if len(owed) > 1:
            out.append("ALSO HAPPENED while time passed; a line or two as news, sights or gossip, then mark shown: "
                       + " | ".join(f"({p}) {_clip(t, 140)}" for _, p, t in owed[:-1]))
    for t in sorted((t for t in led["threads"] if t.get("due") is not None), key=lambda t: t["due"]):
        if t["due"] <= now:
            late = f"{fmt_span(now - t['due'])} late" if now - t["due"] >= 15 else "due now"
            out.append(f"OWED ({t['id']}, {late}): {t['kind']}: {_dot(t['text'])}{_dm(t)} Deliver it, or show why it failed.")
    quiet = meter["exchange"] - meter["moved_at"]
    if quiet >= STALL_AFTER and not led["holds"]:
        ready = [p for p in led["pressures"] if p["at"] < len(p["steps"]) and not p.get("owed")]
        loose = next((p for p in ready if p.get("next") is None), None)
        timed = min((p for p in ready if p.get("next") is not None), key=lambda p: p["next"], default=None)
        how = (f"Fire {p_ref(loose)} now ({loose['steps'][loose['at']]})" if loose
               else f"Bring a consequence to them, or skip ahead to the next thing on the clock ({timed['name']}, in "
                    f"{fmt_span(timed['next'] - now)}; it keeps its own time)" if timed
               else "Cut to the next real decision, or bring a consequence to them")
        out.append(f"STALLED: {quiet} exchanges and nothing has changed. {how}. Don't ask 'what do you do?' into an empty room.")
    if campaign and meter["exchange"] >= 2 and not any(p["at"] < len(p["steps"]) for p in led["pressures"]) \
            and not any(t["kind"] == "threat" for t in led["threads"]) and (Path(campaign) / "CAMPAIGN_ARC.md").exists():
        out.append("Nothing is moving off screen: no pressure with steps left and no threat on file. File what the villains do next, and when, "
                   "from CAMPAIGN_ARC.md (pressures; a one-off on a date is a thread of kind threat with due).")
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
    """Facts about whoever is in the scene or named in the text. Among equals, the two newest first, then what people
    know, said, agreed and ruled, then plain details: in a long campaign those are what gets contradicted."""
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
    fresh = {i for _, i, _ in sorted(scored, key=lambda s: s[1])[:2]}
    return [f for _, _, f in sorted(scored, key=lambda s: (s[0], s[1] not in fresh, s[2]["kind"] == "detail", s[1]))]


def player_characters(led: dict, campaign: Path | None) -> list[str]:
    """Whose choices are the players': everyone with a sheet, unless the ledger has them as an ally or foe."""
    return [n for n in (characters(campaign) if campaign else {}) if (led["who"].get(n) or {}).get("side", "pc") == "pc"]


def pronouns_on_record(campaign: Path | None, name: str) -> str:
    """Pronouns the campaign's own NPC record settled on, when it plainly uses one set about one person."""
    rec = npcs(campaign).get(name) if campaign else None
    if not isinstance(rec, dict):
        return ""
    told = str(rec.get("pronouns") or "")
    if told:
        return told[:24]
    text = re.sub(r'"[^"]*"', " ", " ".join(str(rec.get(k) or "") for k in ("description", "bio", "notes"))).lower()
    first = re.search(r"\b(he|his|him|she|her|hers)\b", text)
    he, she = len(re.findall(r"\b(?:he|his|him)\b", text)), len(re.findall(r"\b(?:she|hers?)\b", text))
    if not first:
        return ""
    if he + she < 2:   # one stray word may be about someone else
        return ""
    if he and not she:
        return "he/him"
    if she and not he:
        return "she/her"
    return ""


def called(led: dict, name: str) -> str:
    p = (led.get("pronouns") or {}).get(name)
    return f" ({p})" if p else ""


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
    mine = player_characters(led, campaign)
    if mine:
        runs = [call(led, n) for n in led.get("player_runs") or []]
        L.append(("PLAYERS' CHARACTERS: " if len(mine) > 1 else "THE PLAYER IS: ") + ", ".join(call(led, n) for n in mine)
                 + (f" (and decides for {', '.join(runs)})" if runs else "") + ". You decide for everyone else.")
    if led["who"]:
        L.append("WHERE EVERYONE IS:")
        for n, w in led["who"].items():
            away = elsewhere(led, w)
            bits = [f"NOT HERE, at {away}" if away else "", w.get("at") or ("" if w.get("xy") else "position not set")]
            if w.get("xy"):
                bits.append(f"square {w['xy'][0]},{w['xy'][1]}")
            if w.get("doing"):
                bits.append(w["doing"])
            old = led["meter"]["exchange"] - w.get("seen", led["meter"]["exchange"])
            if old >= POSITION_OLD:
                bits.append(f"last updated {old} posts ago, so check it" if party else f"last updated {old} exchanges ago, so check it")
            if w.get("hidden"):
                bits.append("out of the others' sight" if w.get("side") == "pc" else "HIDDEN from players")
            c = chars.get(n)
            if c:
                cond = ", ".join(map(str, c.get("conditions") or []))
                bits.append(f"HP {c.get('hit_points_current')}/{c.get('hit_points_max')}, AC {c.get('armor_class')}"
                            + (f", {cond}" if cond else ""))
                bits.append(bonuses(c))
            L.append(f"- {call(led, n)}{called(led, n)} [{w.get('side')}]: " + "; ".join(b for b in bits if b))
        d = distances(led)
        if d:
            L.append("DISTANCES (computed): " + " | ".join(d))
    absent = [f"{call(led, n)} {p}" for n, p in (led.get("pronouns") or {}).items() if n not in led["who"]]
    if absent:
        L.append("PRONOUNS of people elsewhere: " + "; ".join(absent[-25:]))
    on_file = relevant_facts(led, text)
    facts = on_file[:BRIEF_FACTS]
    if facts:
        L.append("ON FILE about who is here or named:")
        label = {"knows": "knows", "doesnt_know": "does NOT know", "reskin": "agreed flavor", "said": "said",
                 "deal": "deal", "ruling": "ruling", "detail": "fact"}
        L += [f"- {f['id']} {', '.join(f['about'])} ({label[f['kind']]}): {_clip(f['text'], 220)}" for f in facts]
        if len(on_file) > len(facts):
            more = sorted({a for f in on_file[BRIEF_FACTS:] for a in f["about"]})[:6]
            L.append(f"- and {len(on_file) - len(facts)} older ones: ledger_read about any of {', '.join(more)} before saying what they know or said")
    if campaign:
        ws = set(words(text))
        people = npcs(campaign)
        named = [n for n in people if n in led["who"] or mentions(n, ws)][:4]
        for n in named:
            bio = people[n].get("bio") or people[n].get("description") or ""
            if bio:
                L.append(f"- {n}{called(led, n)}, NPC record: {_clip(bio, 260)}")
    pend = [t for t in led["threads"] if t.get("due") is None or t["due"] > led["now"]]
    if pend:
        L.append("OPEN THREADS:")
        # what's due soonest, then what touches this scene, then the newest
        near = set(words(" ".join([text, sc.get("place", "")]))) | {w for n in led["who"] for w in name_keys(n)}
        order = sorted(pend, key=lambda t: (t.get("due") is None, t.get("due") or 0, -len(near & set(words(t["text"] + " " + str(t.get("who") or "")))),
                                            -t.get("since", 0)))
        dated = [t for t in order if t.get("due") is not None][:BRIEF_DATED]
        shown_t = dated + [t for t in order if t.get("due") is None][:BRIEF_THREADS - len(dated)]
        if len(pend) > len(shown_t):
            L.append(f"- ({len(pend) - len(shown_t)} more not listed; ledger_read about 'everything' to see them, and close the dead ones)")
        for t in shown_t:
            when = f" in {fmt_span(t['due'] - led['now'])}" if t.get("due") is not None else (f" when {t['when']}" if t.get("when") else "")
            L.append(f"- {t['id']} {t['kind']}{when}: {_clip(t['text'], 150)}{_clip(_dm(t), 150)}")
    live = [p for p in led["pressures"] if p["at"] < len(p["steps"])]
    if live:
        L.append("PRESSURES (off screen, moving anyway):")
        for p in live[:5]:
            when = f" in {fmt_span(p['next'] - led['now'])}" if p.get("next") is not None else " when you fire it"
            L.append(f"- {p_ref(p)} {p['at']}/{len(p['steps'])}, next{when}: {_clip(p['steps'][p['at']], 150)}")
    if led["stakes"]:
        L.append("STAKES: " + " | ".join(f"{short(n)}: {_clip(s, 400)}" for n, s in led["stakes"].items()))
    for note in led.get("lint") or []:
        L.append(f"LAST MESSAGE SLIPPED: {note}")
    return "\n".join(L)


_SKILLS = {"acrobatics": "dexterity", "animal handling": "wisdom", "arcana": "intelligence", "athletics": "strength",
           "deception": "charisma", "history": "intelligence", "insight": "wisdom", "intimidation": "charisma",
           "investigation": "intelligence", "medicine": "wisdom", "nature": "intelligence", "perception": "wisdom",
           "performance": "charisma", "persuasion": "charisma", "religion": "intelligence", "sleight of hand": "dexterity",
           "stealth": "dexterity", "survival": "wisdom"}


def bonuses(c: dict) -> str:
    """'initiative +2, Stealth +7, Perception +3': what to add, worked out from the sheet, Expertise and Alert included."""
    def mod(ability):
        a = (c.get("abilities") or {}).get(ability)
        return ((a.get("score", 10) if isinstance(a, dict) else 10) - 10) // 2
    if not c.get("abilities"):
        return ""
    level = sum(int(k.get("level") or 0) for k in c.get("classes") or [] if isinstance(k, dict)) or 1
    prof = 2 + (level - 1) // 4
    feats = " | ".join(str(f.get("name", "")) for f in c.get("features") or [] if isinstance(f, dict)).lower()
    expert = " ".join(re.findall(r"expertise:([^|]*)", feats))
    for f in c.get("features") or []:   # "...of your choice: Arcana, History (Religion, Arcana). You have Expertise in those two skills."
        told = str(f.get("description", "")) if isinstance(f, dict) else ""
        if re.search(r"\bexpertise\b", told, re.I):
            named = [m.group(1) for m in re.finditer(r"\(([^()]*)\)", told)] + re.findall(r"expertise (?:in|with):? ([^.;]*)", told, re.I)
            picked = {sk for sk in _SKILLS for n in named if sk in n.lower()}
            expert += " " + " ".join(picked) if len(picked) <= 3 else ""
    new_rules = str(c.get("rules_version") or "2024") != "2014"
    out = [f"initiative {mod('dexterity') + (prof if new_rules and re.search(r'(^|[ :])alert($| )', feats) else 0):+d}"]
    for s in c.get("skill_proficiencies") or []:
        low = str(s).lower()
        ability = _SKILLS.get(low)
        if ability:
            extra = max(1, mod("wisdom")) if ("thaumaturge" in feats and low in ("arcana", "religion")
                                              or "magician" in feats and low in ("arcana", "nature")) else 0
            out.append(f"{s} {mod(ability) + prof * (2 if low in expert else 1) + extra:+d}")
    return ", ".join(out)


def review(led: dict) -> str:
    """The whole ledger, oldest first, with ids: for a tidy-up at the end of a session or a check against the notes."""
    def age(at):
        return f"{fmt_span(max(0, led['now'] - at))} old"
    L = [f"NOW: {fmt_time(led['now'])}", f"THREADS ({len(led['threads'])}):"]
    for t in sorted(led["threads"], key=lambda t: t.get("since", 0)):
        due = f", due {fmt_time(t['due'])}" if t.get("due") is not None else f", when {t['when']}" if t.get("when") else ""
        L.append(f"- {t['id']} {t['kind']}{due} ({age(t.get('since', 0))}{'' if t.get('public') else ', DM only'}): {_clip(t['text'], 200)}{_clip(_dm(t), 160)}")
    L.append(f"PRESSURES ({len(led['pressures'])}):")
    for p in led["pressures"]:
        when = f", next {fmt_time(p['next'])}" if p.get("next") is not None else ", fired by hand"
        L.append(f"- {p_ref(p)} {p['at']}/{len(p['steps'])}{when}: " + (" / ".join(_clip(x, 110) for x in p["steps"][p["at"]:]) or "used up; drop it"))
    L.append(f"FACTS ({len(led['facts'])}):")
    L += [f"- {f['id']} {f['kind']} ({'public' if f.get('public') else 'DM only'}) {', '.join(f['about'])}: {_clip(f['text'], 200)}" for f in led["facts"]]
    return "\n".join(L)


def recall(led: dict, campaign: Path, about: str) -> str:
    """Everything on file that mentions a name, person, place or word."""
    if about.strip().lower() in ("everything", "all", "*"):
        return review(led)
    ws = {w for w in words(about) if len(w) >= 3} or set(words(about))

    def hit(*texts) -> bool:
        return bool(ws & set(words(" ".join(str(t) for t in texts))))
    def lines(facts, most, tag=""):
        """The newest that match, in order, saying how many older ones there are."""
        found = [f for f in facts if hit(*f["about"], f["text"])]
        rows = [f"- {f['id']} ({tag}{f['kind']}, {fmt_time(f['at'])}) {', '.join(f['about'])}: {f['text']}" for f in found[-most:]]
        return ([f"- ({len(found) - most} older {tag}facts match too; ask about something narrower)"] if len(found) > most else []) + rows
    out = lines(led["facts"], 24)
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
    out = out[:40] + lines(led.get("forgotten") or [], 8, "tidied away, ")
    return "\n".join(out) or f"Nothing on file about '{about}'. If you establish something now, file it as a fact."


# --------------------------------------------------------------- public view

def public_view(led: dict, campaign: Path | None = None) -> dict:
    """Only what players may see. Anything hidden, secret or DM-only is left out by construction."""
    def spot(n, w):
        away = elsewhere(led, w)
        e = {"name": n, "short": call(led, n), "side": w.get("side"), "at": w.get("at", ""), "xy": None if away else w.get("xy")}
        return {**e, "place": away} if away else e
    who = [spot(n, w) for n, w in led["who"].items() if not w.get("hidden")]
    # the server shows each of these only to its own player
    own = [spot(n, w) for n, w in led["who"].items() if w.get("hidden") and w.get("side") == "pc"]
    pcs = [w for w in led["who"].values() if w.get("side") == "pc"]
    here = [w for w in pcs if not elsewhere(led, w)]
    # a place only a sneaking character has reached isn't the others' to know
    place = "" if len(pcs) > 1 and here and all(w.get("hidden") for w in here) else led["scene"].get("place", "")
    unseen = [n for n, w in led["who"].items() if w.get("hidden") and w.get("side") != "pc"]
    m = led.get("map")
    if m:
        m = {"w": m["w"], "h": m["h"], "features": [{k: f[k] for k in ("name", "kind", "x", "y", "w", "h")}
                                                    for f in m["features"] if not f.get("hidden")]}
    people = {}
    for f in led["facts"]:
        if f.get("public") and not any(n in f["about"] or mentions(n, set(words(f["text"]))) for n in unseen):
            for a in f["about"]:
                people.setdefault(a, []).append(f["text"])
    return {"v": 1, "place": place, "time": time_words(led["now"]), "day": led["now"] // DAY + 1,
            "clock": f"{led['now'] % DAY // 60:02d}:{led['now'] % 60:02d}", "who": who, "own": own, "map": m,
            "threads": [{"kind": t["kind"], "text": t["text"]} for t in led["threads"] if t.get("public")],
            "closed": [{"kind": t["kind"], "text": t["text"], "how": t.get("how", "")}
                       for t in led.get("closed", []) if t.get("public")][-8:],
            "known": [{"about": a, "facts": fs[-6:]} for a, fs in people.items()], "recap": led.get("recap", "")}
