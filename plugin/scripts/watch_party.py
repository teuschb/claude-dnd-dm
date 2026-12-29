#!/usr/bin/env python3
"""Wait until a player posts, then exit with NEW_POST. Run in the background by the DM's session.

    python3 watch_party.py "<campaign>"      (a campaign name, or the path of its folder)

A post counts while its newest line in party/actions.jsonl says "pending", so one that arrived
while nobody was watching is reported at once. While waiting, party/dm_watching is touched
every few seconds: the player page shows "DM is listening" as long as that file is fresh.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dnd_paths  # noqa: E402

EVERY = 3.0
BEAT = 12.0


def pending(feed: Path) -> int:
    status: dict[str, str] = {}
    try:
        with feed.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                    status[row["id"]] = row.get("status", "")
                except (ValueError, KeyError, TypeError):
                    continue  # a line still being written
    except OSError:
        return 0
    return sum(s == "pending" for s in status.values())


def find(arg: str) -> Path | None:
    for p in (Path(arg), dnd_paths.data_dir(dnd_paths.project_root()) / "campaigns" / arg):
        if (p / "campaign.json").is_file() or (p / "party").is_dir():
            return p
    return None


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    campaign = find(sys.argv[1])
    if campaign is None:
        print(f"No campaign folder found for {sys.argv[1]!r}.")
        return 2
    feed, beat = campaign / "party" / "actions.jsonl", campaign / "party" / "dm_watching"
    beat.parent.mkdir(exist_ok=True)
    size, touched = -1, 0.0
    try:
        while True:
            now = feed.stat().st_size if feed.exists() else 0
            if now != size:
                size = now
                n = pending(feed)
                if n:
                    print(f"NEW_POST ({n} waiting)")
                    return 0
            if time.time() - touched > BEAT:
                beat.touch()
                touched = time.time()
            time.sleep(EVERY)
    finally:
        try:
            beat.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    sys.exit(main())
