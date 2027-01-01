"""play.py: listing campaigns and installing the starter adventure; watch_party.py; session start text."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "plugin" / "scripts"
STARTER = SCRIPTS.parent / "adventures" / "the-third-bell"


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def run_script(self, name, *args, stdin=""):
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.root), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run([sys.executable, str(SCRIPTS / name), *args], env=env, input=stdin, capture_output=True, text=True, timeout=60)

    def starter(self, *pcs):
        return self.run_script("play.py", "starter", *[x for p in pcs for x in ("--pc", p)])

    @property
    def camp(self):
        return self.root / "dnd" / "campaigns" / "The Third Bell"

    def load(self, name):
        return json.loads((self.camp / name).read_text(encoding="utf-8"))


class Starter(Base):
    def test_solo(self):
        r = self.starter("brannoch")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(list(self.load("characters.json")), ["Brannoch Hale"])
        self.assertEqual([p.name for p in (self.camp / "sheets").iterdir()], ["Brannoch Hale.md"])
        led = self.load("ledger.json")
        self.assertEqual(list(led["stakes"]), ["Brannoch Hale"])
        self.assertIn("Brannoch Hale", led["who"])
        self.assertTrue((self.camp / "CLAUDE.md").is_file())
        self.assertTrue((self.root / "dnd" / "rulebook_cache" / "srd_2024").is_dir())
        self.assertIn("campaigns/", (self.root / "dnd" / ".gitignore").read_text(encoding="utf-8"))

    def test_party(self):
        r = self.starter("Teasel=Sam", "ione=Alex", "none")
        self.assertEqual(r.returncode, 0, r.stderr)
        chars = self.load("characters.json")
        self.assertEqual({n: c["player_name"] for n, c in chars.items()}, {"Teasel Underbough": "Sam", "Sister Ione Marsh": "Alex"})
        self.assertTrue((self.camp / "DM_LOOP.md").is_file())
        self.assertIn("Drowned Hand 2", self.load("ledger.json")["who"])

    def test_players_see_nothing_secret(self):
        r = self.starter("cael")
        shown = r.stdout + (self.camp / "table_public.json").read_text(encoding="utf-8")
        for secret in ("Skerry", "Salt Room", "hag", "Drowned", "ROAKE", "Edda"):
            self.assertNotIn(secret, shown)

    def test_never_overwrites(self):
        self.starter("cael")
        (self.camp / "mine.txt").write_text("x", encoding="utf-8")
        r = self.starter("brannoch")
        self.assertEqual(r.returncode, 1)
        self.assertTrue((self.camp / "mine.txt").is_file())
        self.assertEqual(list(self.load("characters.json")), ["Cael Verrin"])

    def test_unknown_character_changes_nothing(self):
        r = self.starter("gandalf")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.root / "dnd").exists())

    def test_skill_lists_the_same_characters(self):
        names = json.loads((STARTER / "starter.json").read_text(encoding="utf-8"))["characters"]
        skill = (SCRIPTS.parent / "skills" / "play" / "SKILL.md").read_text(encoding="utf-8")
        for name in names:
            self.assertIn(name, skill)


class Files(Base):
    def test_adds_what_is_missing_and_keeps_the_rest(self):
        self.starter("brannoch")
        (self.camp / "PLAYER_FEEDBACK.md").unlink()
        (self.camp / "setting.md").write_text("mine", encoding="utf-8")
        r = self.run_script("play.py", "files", "the third bell", "--party")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PLAYER_FEEDBACK.md", r.stdout)
        self.assertIn("DM_LOOP.md", r.stdout)
        self.assertEqual((self.camp / "setting.md").read_text(encoding="utf-8"), "mine")

    def test_posts_are_shared_in_a_new_party_game_only(self):
        self.starter("brannoch")
        flag = self.camp / "party" / "settings.json"
        self.assertFalse(flag.exists())
        flag.parent.mkdir(exist_ok=True)
        (flag.parent / "actions.jsonl").write_text("", encoding="utf-8")   # a game already under way
        self.run_script("play.py", "files", "the third bell", "--party")
        self.assertFalse(flag.exists())
        (flag.parent / "actions.jsonl").unlink()
        self.run_script("play.py", "files", "the third bell", "--party")
        self.assertEqual(json.loads(flag.read_text(encoding="utf-8")), {"show_posts": True})

    def test_unknown_campaign(self):
        r = self.run_script("play.py", "files", "Nope")
        self.assertEqual(r.returncode, 1)
        self.assertIn("create_campaign first", r.stdout)


class Status(Base):
    def test_not_opted_in(self):
        self.assertIn("No D&D here yet", self.run_script("play.py", "status").stdout)
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(self.run_script("session_context.py", stdin="{}").stdout, "")

    def test_lists_campaigns(self):
        self.starter("brannoch")
        self.assertIn("The Third Bell: Brannoch Hale (Fighter 1); last touched today", self.run_script("play.py", "status").stdout)
        start = self.run_script("session_context.py", stdin="{}").stdout
        self.assertIn("The Third Bell", start)
        self.assertIn("dnd-dm:play", start)

    def test_unfilled_plan_is_flagged(self):
        self.starter("brannoch")
        template = SCRIPTS.parent / "templates" / "CAMPAIGN_ARC.md"
        (self.camp / "CAMPAIGN_ARC.md").write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertIn("secret plan unfilled", self.run_script("play.py", "status").stdout)


class Watch(Base):
    def post(self, status):
        feed = self.camp / "party" / "actions.jsonl"
        feed.parent.mkdir(exist_ok=True)
        with feed.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": "act_1", "text": "hi", "status": status}) + "\n")

    def test_waiting_post_is_reported_at_once(self):
        self.starter("brannoch")
        self.post("pending")
        self.assertIn("NEW_POST", self.run_script("watch_party.py", "The Third Bell").stdout)

    def test_waits_through_answered_posts(self):
        self.starter("brannoch")
        self.post("pending")
        self.post("resolved")
        threading.Timer(1.5, lambda: self.post("pending")).start()
        start = time.time()
        r = self.run_script("watch_party.py", "The Third Bell")
        self.assertIn("NEW_POST", r.stdout)
        self.assertGreater(time.time() - start, 1)
        self.assertFalse((self.camp / "party" / "dm_watching").exists())

    def test_unknown_campaign(self):
        self.assertEqual(self.run_script("watch_party.py", "Nope").returncode, 2)


if __name__ == "__main__":
    unittest.main()
