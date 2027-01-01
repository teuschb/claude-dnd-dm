#!/usr/bin/env python3
"""The front door's helper: what campaigns exist, and installing the ready-made starter.

    python3 play.py status
    python3 play.py starter --pc Brannoch [--pc "Teasel=Sam"] [--pc none] [--data-dir dnd]
    python3 play.py files "<campaign>" [--party]

`files` puts the template files into a campaign made with create_campaign. `starter` opts the project in if needed and copies adventures/the-third-bell into the data
dir, keeping only the chosen characters. It never overwrites a campaign. Its output is safe
for players to see: no plot.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dnd_paths  # noqa: E402
import dnd_setup  # noqa: E402
import ledger_core as core  # noqa: E402

ADVENTURE = dnd_paths.PLUGIN_ROOT / "adventures" / "the-third-bell"
TEMPLATES = dnd_paths.PLUGIN_ROOT / "templates"


def _read(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _ago(mtime: float) -> str:
    days = int((time.time() - mtime) // 86400)
    return "today" if days < 1 else "yesterday" if days == 1 else f"{days} days ago"


def campaigns(data: Path) -> list[dict]:
    """Every campaign, most recently played first."""
    out = []
    try:
        folders = [p for p in (data / "campaigns").iterdir() if (p / "campaign.json").is_file()]
    except OSError:
        return []
    for folder in folders:
        chars = core.characters(folder)
        pcs = []
        for c in chars.values():
            if not isinstance(c, dict) or not c.get("name"):
                continue
            level = sum(int(k.get("level") or 0) for k in c.get("classes") or [])
            cls = "/".join(k.get("name", "") for k in c.get("classes") or [])
            pcs.append(f"{c['name']} ({cls} {level})" if cls else c["name"])
        files = [folder / n for n in ("game_state.json", "characters.json", "ledger.json", "campaign.json")]
        arc = folder / "CAMPAIGN_ARC.md"
        try:
            text = arc.read_text(encoding="utf-8")
            truth = re.search(r"^## 1\b[^\n]*\n(.*?)(?=^## |\Z)", text, flags=re.S | re.M)
            plan = "unfilled" if truth and len(truth.group(1).strip()) < 40 else "ready"
        except OSError:
            plan = "missing"
        out.append({"name": _read(folder / "campaign.json", {}).get("name") or folder.name, "folder": folder, "pcs": pcs,
                    "mtime": max(f.stat().st_mtime for f in files if f.exists()), "ledger": core.exists(folder), "plan": plan})
    return sorted(out, key=lambda c: -c["mtime"])


def lines(data: Path) -> list[str]:
    out = []
    for c in campaigns(data):
        flags = [] if c["plan"] == "ready" else [f"secret plan {c['plan']}"]
        flags += [] if c["ledger"] else ["no ledger"]
        out.append(f"- {c['name']}: {', '.join(c['pcs'][:6]) or 'no characters yet'}; last touched {_ago(c['mtime'])}"
                   + (f" ({'; '.join(flags)})" if flags else ""))
    return out


def status() -> int:
    root = dnd_paths.project_root()
    if not dnd_paths.is_dnd_project(root):
        print("No D&D here yet. First game: offer the starter adventure or a new campaign (dnd-dm:play, section 2).")
        return 0
    data = dnd_paths.data_dir(root)
    found = lines(data)
    print(f"Campaigns in {data / 'campaigns'}:" if found else f"Opted in (data dir {data}), but no campaigns yet: dnd-dm:play, section 2.")
    print("\n".join(found))
    return 0


def pick(asked: list[str], names: list[str]) -> dict[str, str | None]:
    """{'Brannoch Hale': player or None} for every --pc."""
    out: dict[str, str | None] = {}
    for raw in asked:
        who, _, player = raw.partition("=")
        who = who.strip()
        if who.lower() in ("none", "own", ""):
            continue
        hits = [n for n in names if who.lower() == n.lower()] or \
               [n for n in names if n.lower().startswith(who.lower()) or any(w.startswith(who.lower()) for w in n.lower().split())]
        if len(hits) != 1:
            raise SystemExit(f"No ready-made character called {who!r}. Choose from: {', '.join(names)}, or none.")
        if hits[0] in out:
            raise SystemExit(f"{hits[0]} was picked twice.")
        out[hits[0]] = player.strip() or None
    return out


def copy_templates(folder: Path, name: str, party: bool, table: str = "") -> list[str]:
    """The files a campaign needs beside dm20's own. Never replaces one that is there."""
    made = []
    for src in [*(TEMPLATES / n for n in ("CAMPAIGN_ARC.md", "setting.md", "ENCOUNTER_LOG.md", "PLAYER_FEEDBACK.md")),
                *sorted((TEMPLATES / ("party-campaign" if party else "solo-campaign")).iterdir())]:
        if (folder / src.name).exists():
            continue
        text = src.read_text(encoding="utf-8").replace("<Campaign Name>", name).replace("<campaign name>", name)
        text = text.replace("<player: character, pronouns, anything to know>", table or "<player: character, pronouns, anything to know>")
        (folder / src.name).write_text(text, encoding="utf-8")
        made.append(src.name)
    if party and not (folder / "party" / "settings.json").exists() and not (folder / "party" / "actions.jsonl").exists():
        (folder / "party").mkdir(exist_ok=True)   # players read each other's posts, unless a game already began without it
        (folder / "party" / "settings.json").write_text('{"show_posts": true}\n', encoding="utf-8")
        made.append("party/settings.json")
    return made


def files(name: str, party: bool) -> int:
    data = dnd_paths.data_dir(dnd_paths.project_root())
    folder = next((c["folder"] for c in campaigns(data) if name.lower() in (c["name"].lower(), c["folder"].name.lower())), None)
    if folder is None:
        print(f"No campaign called {name!r} in {data / 'campaigns'}: create_campaign first. If you just did, the game server is "
              "writing somewhere else: have the user run /mcp and reconnect dm20-protocol, then create it again.")
        return 1
    print(f"Added to {folder}: {', '.join(copy_templates(folder, name, party)) or 'nothing, all there already'}")
    print(f"Tell the worldkeeper agent: campaign folder {folder}; monster statistics {dnd_paths.PLUGIN_ROOT / 'reference' / 'SRD_2024_MONSTERS.md'}")
    return 0


def starter(asked: list[str], data_dir: str | None) -> int:
    meta = json.loads((ADVENTURE / "starter.json").read_text(encoding="utf-8"))
    chosen = pick(asked, list(meta["characters"]))
    root = dnd_paths.project_root()
    if dnd_paths.is_dnd_project(root) and not data_dir:
        data = dnd_paths.data_dir(root)
        dnd_setup.seed_cache(data)
    else:
        data = dnd_setup.optin(root, data_dir)
    folder = data / "campaigns" / meta["name"]
    if folder.exists():
        print(f"{meta['name']!r} already exists at {folder}. Load it to carry on; nothing was changed.")
        return 1
    building = folder.with_name("." + folder.name + ".new")
    shutil.rmtree(building, ignore_errors=True)
    shutil.copytree(ADVENTURE / "campaign", building)
    for name in ("CAMPAIGN_ARC.md", "setting.md"):
        shutil.copyfile(ADVENTURE / name, building / name)
    copy_templates(building, meta["name"], len(asked) > 1, "; ".join(f"{p or 'player'}: {n}" for n, p in chosen.items()))

    chars = json.loads((building / "characters.json").read_text(encoding="utf-8"))
    for name in list(chars):
        if name not in chosen:
            del chars[name]
            (building / "sheets" / f"{name}.md").unlink(missing_ok=True)
        else:
            chars[name]["player_name"] = chosen[name]
    (building / "characters.json").write_text(json.dumps(chars, indent=2, ensure_ascii=False), encoding="utf-8")

    led = core.load(building)
    who = [{"name": n, "side": "pc", "at": meta["characters"][n]["at"], "xy": meta["characters"][n]["xy"]} for n in chosen]
    if len(asked) > 2:  # three or more players: a second one in the water
        who.append({"name": "Drowned Hand 2", "side": "foe", "at": "under the water beyond Jory", "xy": [3, 7], "hidden": True})
    core.update(led, {"stakes": {n: meta["characters"][n]["stake"] for n in chosen}, "who": who,
                      "threads": [{"kind": "goal", "text": meta["characters"][n]["goal"]} for n in chosen]}, building)
    core.save(building, led)
    building.rename(folder)

    print(f"Ready: {meta['name']!r} in {folder}")
    print("Characters: " + (", ".join(n + (f" (played by {p})" if p else "") for n, p in chosen.items()) or "none yet (create_character next)"))
    print(f"Next: load_campaign(\"{meta['name']}\"), read CAMPAIGN_ARC.md there, and play its opening. "
          "The rules, characters, positions and clock are already set.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    s = sub.add_parser("starter")
    s.add_argument("--pc", action="append", default=[], help='a ready-made character, "Name" or "Name=player"; none = made by the player')
    s.add_argument("--data-dir")
    f = sub.add_parser("files")
    f.add_argument("campaign")
    f.add_argument("--party", action="store_true")
    a = ap.parse_args()
    if a.cmd == "files":
        return files(a.campaign, a.party)
    return status() if a.cmd == "status" else starter(a.pc or ["none"], a.data_dir)


if __name__ == "__main__":
    sys.exit(main())
