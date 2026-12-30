#!/usr/bin/env python3
"""MCP server for the table ledger (see ledger_core.py). Standard library only, so it starts instantly.

Speaks JSON-RPC over stdio, one message per line. The data dir is resolved on every call,
so a project that opts in mid-session needs no reconnect for this server.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dnd_paths  # noqa: E402
import ledger_core as core  # noqa: E402

VERSION = dnd_paths.plugin_version()
S = {"type": "string"}
CAMPAIGN = {"type": "string", "description": "Leave out: filled in from the campaign this session loaded."}


def arr(items: dict, desc: str) -> dict:
    return {"type": "array", "items": items, "description": desc}


def obj(props: dict, required=(), desc: str = "") -> dict:
    out = {"type": "object", "properties": props}
    if required:
        out["required"] = list(required)
    if desc:
        out["description"] = desc
    return out


UPDATE_PROPS = {
    "campaign": CAMPAIGN,
    "advance": {**S, "description": "In-world time that passed: '10m', '2h', '1d', 'until dusk', 'until 06:30'. Pressures whose time "
                                    "comes take their next step and are returned to you."},
    "scene": obj({"place": S, "question": {**S, "description": "What this scene will settle, as a question."},
                  "exits": arr(S, "Ways out or on that the players can see."),
                  "new": {"type": "boolean", "description": "Clear the stage: a fresh scene in the same place, or leaving while foes are still on the map."}},
                 desc="A new place clears everyone but the PCs, and all positions. If only some of the party went somewhere, leave the scene and use who.place."),
    "who": arr(obj({"name": S, "at": {**S, "description": "Where, in plain words: 'on the crates by the door'."},
                    "xy": {"type": "array", "items": {"type": "integer"}, "description": "[column,row] in 5-ft squares, from 0. "
                           "Give it in a fight; distances are then computed for you."},
                    "side": {"type": "string", "enum": list(core.SIDES)}, "doing": S,
                    "pronouns": {**S, "description": "he/him, she/her, they/them: once, when someone first appears. Kept from then on."},
                    "player_runs": {"type": "boolean", "description": "Only for someone who isn't a player's character: the player has said they decide "
                                    "what this one does (a familiar, a hireling). Kept until set false."},
                    "place": {**S, "description": "Only when they are NOT in the scene with the others: where they are instead. Empty when they rejoin."},
                    "hidden": {"type": "boolean", "description": "Players don't know they're here. On a PC: the other players can't see where they are (sneaking off, a whisper)."}}, ["name"]),
               "Everyone whose position was set or changed, PCs included."),
    "gone": arr(S, "Names that left the scene."),
    "map": obj({"w": {"type": "integer"}, "h": {"type": "integer"},
                "features": arr(obj({"name": S, "x": {"type": "integer"}, "y": {"type": "integer"}, "w": {"type": "integer"},
                                     "h": {"type": "integer"}, "kind": {"type": "string", "enum": ["wall", "water", "door", "stairs",
                                                                                                  "cover", "hazard", "high"]},
                                     "hidden": {"type": "boolean"}}, ["name", "x", "y"]), "Terrain, in squares from the top left.")},
               ["w", "h"], "A fight map in 5-ft squares. Set it before placing people with xy."),
    "threads": arr(obj({"kind": {"type": "string", "enum": list(core.THREAD_KINDS)},
                        "text": {**S, "description": "Player-safe wording; players see it in their journal."},
                        "dm": {**S, "description": "The hidden side: what will really happen."},
                        "due": {**S, "description": "'+3h', 'dusk', 'tomorrow 07:00', 'day 3 18:00'"},
                        "when": {**S, "description": "An event instead of a time."}, "public": {"type": "boolean"},
                        "id": {**S, "description": "Only to change an existing one."}}),
                   "New or changed threads. File a promise the moment anyone makes one."),
    "done": arr(obj({"id": S, "how": {**S, "description": "How it ended, player-safe."}}, ["id"]), "Threads that are settled."),
    "pressures": arr(obj({"name": {**S, "description": "A bland codename; the player may see tool calls."},
                          "steps": arr(S, "What the players will see or hear happen, one per step, worst last."),
                          "every": {**S, "description": "'6h', '1d'. Leave out to fire by hand."},
                          "first": {**S, "description": "When the first step lands, if not after one interval."}}, ["name", "steps"]),
                     "What villains and events do on their own schedule."),
    "fire": arr(S, "Pressure ids to push one step now."),
    "shown": arr(S, "Pressure ids whose owed step you just put on screen."),
    "drop": arr(S, "Pressure ids that are over."),
    "facts": arr(obj({"about": arr(S, "Names it comes back with."), "text": S,
                      "kind": {"type": "string", "enum": list(core.FACT_KINDS)},
                      "public": {"type": "boolean", "description": "Show it in the players' journal."},
                      "id": {**S, "description": "Only to correct one on file: its id, and what changes."}}),
                 "Agreed flavor (reskin), who knows or doesn't know what, deals, rulings, names and details you made up."),
    "forget": arr(S, "Fact ids that are no longer true."),
    "stakes": {"type": "object", "additionalProperties": S, "description": "PC name -> why the main conflict is personal to them."},
    "hold": obj({"pc": S, "reaction": S, "trigger": {**S, "description": "What they may react to, with bare totals."},
                 "pending": {**S, "description": "What applies if they decline, e.g. '7 piercing to Lou'."}}, ["pc", "trigger"],
                "A player may react: file it before applying anything, then ask them."),
    "release": obj({"id": S, "used": {"type": "boolean", "description": "true: they react. false: they decline."},
                    "answer": {**S, "description": "What the player said. Not answered yet: don't release."}}, ["id", "used", "answer"]),
    "recap": {**S, "description": "'The story so far' for the players' page: 2-5 sentences, player-safe."},
    "moved": {**S, "description": "What changed for good in this exchange (a door opened, a lie exposed). Leave out if nothing did."},
    "set_time": {**S, "description": "Correct the clock without time passing: 'day 2 18:00'."},
}
TOOLS = [
    {"name": "ledger_update",
     "description": "Write down what changed at the table: time, scene, positions, promises, pressures, facts, held reactions. One call per "
                    "exchange, before you narrate, with only what changed. Returns what you owe the players now, plus warnings "
                    "(moved too far, pressure stepped).",
     "inputSchema": obj(UPDATE_PROPS)},
    {"name": "ledger_read",
     "description": "Read the ledger. With no arguments: the current brief and the map. With about: everything on file that mentions a name, "
                    "place or word (facts, threads, NPC and location records, past session notes); about 'everything' lists the whole ledger with ids, for a tidy-up. Use it before saying what someone knows, "
                    "said, promised or charged.",
     "inputSchema": obj({"campaign": CAMPAIGN, "about": S})},
]


def campaign_dir(args: dict) -> Path:
    root = dnd_paths.data_dir() / "campaigns"
    name = args.get("campaign")
    if not name:
        raise core.LedgerError("no campaign: call load_campaign first (or pass campaign=<name>)")
    path = root / str(name)
    if path.resolve().parent != root.resolve() or not path.is_dir():
        have = ", ".join(sorted(p.name for p in root.iterdir() if p.is_dir())) if root.is_dir() else "none"
        raise core.LedgerError(f"no campaign folder '{name}'. Campaigns: {have or 'none'}")
    return path


def call(name: str, args: dict) -> str:
    camp = campaign_dir(args)
    if name == "ledger_read":
        led = core.load(camp)
        if args.get("about"):
            return core.recall(led, camp, args["about"])
        grid = core.ascii_map(led)
        return core.brief(led, camp) + (f"\n\nMAP (5-ft squares; not for players if anyone is hidden):\n{grid}" if grid else "")
    if name == "ledger_update":
        unknown = set(args) - set(UPDATE_PROPS)
        if unknown:
            raise core.LedgerError(f"unknown field(s): {', '.join(sorted(unknown))}. Fields: {', '.join(UPDATE_PROPS)}")
        with core.locked(camp):
            led = copy.deepcopy(core.load(camp))
            notes = core.update(led, args, camp)
            core.save(camp, led)
        owed = core.obligations(led, camp)
        out = ["Saved."] + notes
        if owed:
            out += ["You owe the table:"] + [f"- {o}" for o in owed[:7]]
        d = core.distances(led)
        if d and (args.get("who") or args.get("gone")):
            out.append("Distances: " + " | ".join(d))
        return "\n".join(out)
    raise core.LedgerError(f"unknown tool {name}")


def handle(msg: dict) -> dict | None:
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:
        return None
    if method == "initialize":
        ver = (msg.get("params") or {}).get("protocolVersion") or "2024-11-05"
        return {"protocolVersion": ver, "capabilities": {"tools": {}}, "serverInfo": {"name": "dnd-dm-ledger", "version": VERSION}}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        p = msg.get("params") or {}
        try:
            text, err = call(p.get("name", ""), p.get("arguments") or {}), False
        except core.LedgerError as exc:
            text, err = f"Nothing saved: {exc}", True
        except Exception as exc:  # a bug here must not kill the server mid-session
            text, err = f"Nothing saved: ledger error ({type(exc).__name__}: {exc}). Carry on, and keep the fact in game_state.notes.", True
        return {"content": [{"type": "text", "text": text}], "isError": err}
    raise LookupError(method)


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        if not isinstance(msg, dict):
            continue
        try:
            result = handle(msg)
            if result is None:
                continue
            reply = {"jsonrpc": "2.0", "id": msg["id"], "result": result}
        except LookupError as exc:
            reply = {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": f"method not found: {exc}"}}
        sys.stdout.write(json.dumps(reply, ensure_ascii=True) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
