"""The table ledger: time, positions, promises, pressures, held reactions, player-safe view, hooks and MCP server."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugin" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import ledger_core as core  # noqa: E402
import ledger_hooks as hooks  # noqa: E402

DM20 = "mcp__plugin_dnd-dm_dm20-protocol__"


class Times(unittest.TestCase):
    def test_clock(self):
        for text, want in (("18:30", 1110), ("6pm", 1080), ("12am", 0), ("12 pm", 720), ("dusk", 1080)):
            self.assertEqual(core.parse_clock(text), want, text)
        for bad in ("soon", "25:00", "13pm", "7"):
            with self.assertRaises(core.LedgerError, msg=bad):
                core.parse_clock(bad)

    def test_span(self):
        for text, want in (("2h", 120), ("1d 6h", 1800), ("45 minutes", 45), ("1.5h", 90), ("round", 0), ("2 hours and 10 min", 130)):
            self.assertEqual(core.parse_span(text), want, text)
        for bad in ("a while", "3 weeks", ""):
            with self.assertRaises(core.LedgerError, msg=bad):
                core.parse_span(bad)

    def test_when(self):
        now = core.DAY + 600  # day 2, 10:00
        self.assertEqual(core.parse_when("+3h", now), now + 180)
        self.assertEqual(core.parse_when("dusk", now), core.DAY + 1080)
        self.assertEqual(core.parse_when("dawn", now), 2 * core.DAY + 360)
        self.assertEqual(core.parse_when("tomorrow 07:00", now), 2 * core.DAY + 420)
        self.assertEqual(core.parse_when("day 5 18:00", now), 4 * core.DAY + 1080)


class Updates(unittest.TestCase):
    def setUp(self):
        self.led = core.empty()

    def up(self, **args):
        return core.update(self.led, args)

    def test_late_promise_is_owed_until_closed(self):
        self.up(threads=[{"kind": "promise", "text": "Hobb brings the key", "due": "+2h", "dm": "he sold it"}])
        self.assertFalse(any("OWED" in o for o in core.obligations(self.led)))
        self.up(advance="3h")
        owed = "\n".join(core.obligations(self.led))
        self.assertIn("1h late", owed)
        self.assertIn("he sold it", owed)
        self.up(done=[{"id": "t1", "how": "he came empty-handed"}])
        self.assertFalse(any("OWED" in o for o in core.obligations(self.led)))

    def test_pressure_fires_with_time_and_stays_owed_until_shown(self):
        self.up(pressures=[{"name": "Grey", "every": "6h", "steps": ["a boat burns", "the gate closes"]}])
        self.assertTrue(any("a boat burns" in n for n in self.up(advance="6h")))
        self.assertTrue(any("SHOW NOW" in o for o in core.obligations(self.led)))
        self.up(shown=["p1"])
        self.assertFalse(any("SHOW NOW" in o for o in core.obligations(self.led)))
        self.up(advance="2d")
        self.assertEqual(self.led["pressures"][0]["at"], 2)

    def test_correcting_the_clock_is_not_time_passing(self):
        self.up(pressures=[{"name": "Grey", "every": "6h", "steps": ["x"]}])
        self.up(set_time="day 3 18:00")
        self.assertEqual(self.led["pressures"][0]["at"], 0)
        self.assertEqual(self.led["pressures"][0]["next"], self.led["now"] + 360)

    def test_distances_and_impossible_moves(self):
        self.up(map={"w": 20, "h": 10}, who=[{"name": "Ana", "side": "pc", "xy": [0, 0]}, {"name": "Orc", "side": "foe", "xy": [3, 4]}])
        self.assertIn("Orc 20 ft", core.distances(self.led)[0])
        self.assertTrue(any("more than a 30 ft" in n for n in self.up(who=[{"name": "Ana", "xy": [9, 0]}])))
        with self.assertRaises(core.LedgerError):
            self.up(who=[{"name": "Ana", "xy": [20, 0]}])

    def test_new_place_clears_others_and_squares(self):
        self.up(scene={"place": "Dock", "question": "?"}, map={"w": 5, "h": 5},
                who=[{"name": "Ana", "side": "pc", "xy": [0, 0], "at": "the rail"}, {"name": "Orc", "side": "foe"}])
        self.up(scene={"place": "Inn"})
        self.assertEqual(list(self.led["who"]), ["Ana"])
        self.assertNotIn("xy", self.led["who"]["Ana"])
        self.assertIsNone(self.led["map"])

    def test_stall_and_reset(self):
        self.up(scene={"place": "Dock", "question": "?"})
        for _ in range(core.STALL_AFTER):
            core.exchange(self.led)
        self.assertTrue(any("STALLED" in o for o in core.obligations(self.led)))
        self.up(moved="the door is open")
        self.assertFalse(any("STALLED" in o for o in core.obligations(self.led)))

    def test_silence_does_not_release_a_held_reaction(self):
        self.up(hold={"pc": "Ana", "reaction": "Shield", "trigger": "arrow, 17 to hit"})
        with self.assertRaises(core.LedgerError):
            self.up(release={"id": "h1"})
        self.up(release={"id": "h1", "answer": "declines"})
        self.assertEqual(self.led["holds"], [])

    def test_public_view_leaks_nothing_hidden(self):
        self.up(scene={"place": "Dock", "question": "SECRETQ"}, map={"w": 9, "h": 9, "features": [
                    {"name": "SECRETPIT", "x": 1, "y": 1, "hidden": True}, {"name": "crates", "x": 2, "y": 2}]},
                who=[{"name": "Ana", "side": "pc", "xy": [0, 0]}, {"name": "SECRETSNIPER", "side": "foe", "xy": [8, 8], "hidden": True}],
                threads=[{"kind": "lead", "text": "the ledger page", "dm": "SECRETDM"}, {"kind": "threat", "text": "SECRETTHREAT"}],
                pressures=[{"name": "SECRETP", "steps": ["SECRETSTEP"]}], stakes={"Ana": "SECRETSTAKE"},
                facts=[{"about": "Bo", "text": "SECRETFACT"}, {"about": "Bo", "text": "runs the inn", "public": True}])
        blob = json.dumps(core.public_view(self.led))
        self.assertNotIn("SECRET", blob)
        self.assertIn("runs the inn", blob)
        self.assertIn("crates", blob)

    def test_only_relevant_facts_come_back(self):
        self.up(facts=[{"about": "Teo", "text": "Sneak Attack is the Audit", "kind": "reskin"},
                       {"about": "Nobody Else", "text": "irrelevant"}])
        got = [f["text"] for f in core.relevant_facts(self.led, "Teo stabs him")]
        self.assertEqual(got, ["Sneak Attack is the Audit"])


    def test_a_sneaking_character_is_kept_from_the_others(self):
        led = core.empty()
        core.update(led, {"scene": {"place": "Pier"}, "who": [{"name": "Ann Vale", "side": "pc", "at": "in the skiff", "hidden": True},
                                                              {"name": "Bo", "side": "pc", "at": "on the pier"}]})
        view = core.public_view(led)
        self.assertEqual([w["name"] for w in view["who"]], ["Bo"])
        self.assertEqual([w["name"] for w in view["own"]], ["Ann Vale"])

    def test_times_a_model_writes(self):
        now = core.parse_when("day 2 18:00", 0)
        self.assertEqual(core.parse_when("36h", now), now + 36 * 60)
        self.assertEqual(core.parse_when("1d", now), now + core.DAY)
        self.assertEqual(core.parse_when("in 2 hours", now), now + 120)
        self.assertEqual(core.parse_when("6pm", now), now + core.DAY)

    def test_a_promise_without_a_time_is_kept_and_queried(self):
        led = core.empty()
        notes = core.update(led, {"threads": [{"kind": "promise", "text": "Bring the culprit"}]})
        self.assertEqual(led["threads"][0]["text"], "Bring the culprit")
        self.assertIn("has no time", " ".join(notes))

    def test_foes_keep_their_whole_name(self):
        led = core.empty()
        core.update(led, {"scene": {"place": "Pier"}, "map": {"w": 9, "h": 9}, "who": [
            {"name": "Ann Vale", "side": "pc", "xy": [0, 0]}, {"name": "Drowned Hand", "side": "foe", "xy": [2, 0]}]})
        self.assertEqual(core.distances(led), ["from Ann: Drowned Hand 10 ft"])


class Dice(unittest.TestCase):
    def test_wrong_sums_and_unrolled_numbers(self):
        self.assertTrue(hooks.dice_problems("Stealth check: 6 + 3 = 10", {6}))
        self.assertTrue(hooks.dice_problems("**Stealth: 25** (18 + 7)", {4}))
        self.assertFalse(hooks.dice_problems("**Stealth: 25** (18 + 7)", {18}))
        self.assertFalse(hooks.dice_problems("You pay 6 + 3 = 9 gold", set()))


class Wired(unittest.TestCase):
    """The hooks and the server as processes, on a copy of the fixture project."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.proj = self.tmp / "p"
        shutil.copytree(ROOT / "tests" / "fixtures" / "project", self.proj)
        self.camp = next((self.proj / "rpg/dnd/campaigns").iterdir())
        self.env = {**os.environ, "CLAUDE_PLUGIN_DATA": str(self.tmp / "data"), "CLAUDE_PROJECT_DIR": str(self.proj)}

    def hook(self, script, mode, **payload):
        payload = {"session_id": "s1", "cwd": str(self.proj), **payload}
        return subprocess.run([sys.executable, str(SCRIPTS / script), mode], input=json.dumps(payload), capture_output=True,
                              text=True, env=self.env, timeout=20)

    def load(self):
        self.hook("guard_active_campaign.py", "post", tool_name=DM20 + "load_campaign", tool_input={"name": self.camp.name},
                  tool_response={"result": f"Loaded campaign: '{self.camp.name}'. Campaign is now active!"})

    def pc(self):
        return next(iter(core.characters(self.camp)))

    def test_silent_without_a_ledger(self):
        self.load()
        out = self.hook("ledger_hooks.py", "prompt", prompt="I look around")
        self.assertEqual((out.returncode, out.stdout), (0, ""))
        self.assertFalse((self.camp / "ledger.json").exists())

    def test_prompt_brief_and_held_guard(self):
        self.load()
        led = core.load(self.camp)
        core.update(led, {"hold": {"pc": self.pc(), "reaction": "Shield", "trigger": "arrow 17"}}, self.camp)
        core.save(self.camp, led)
        self.assertIn("HELD REACTION", self.hook("ledger_hooks.py", "prompt", prompt="hm").stdout)
        self.assertEqual(self.hook("ledger_hooks.py", "prompt", prompt="/clear").stdout, "")
        held = self.hook("ledger_hooks.py", "held", tool_name=DM20 + "update_character",
                         tool_input={"name_or_id": self.pc(), "hit_points_current": 1})
        self.assertEqual(held.returncode, 2)
        ok = self.hook("ledger_hooks.py", "held", tool_name=DM20 + "update_character", tool_input={"name_or_id": self.pc(), "notes": "x"})
        self.assertEqual(ok.returncode, 0)

    def test_campaign_is_filled_in(self):
        self.assertEqual(self.hook("ledger_hooks.py", "campaign", tool_input={"advance": "1h"}).returncode, 2)
        self.load()
        out = json.loads(self.hook("ledger_hooks.py", "campaign", tool_input={"advance": "1h"}).stdout)
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"], {"advance": "1h", "campaign": self.camp.name})

    def test_server_saves_good_updates_and_rejects_bad_ones_whole(self):
        def rpc(i, name, args):
            return json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                               "params": {"name": name, "arguments": {"campaign": self.camp.name, **args}}})
        lines = [json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}),
                 json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                 rpc(1, "ledger_update", {"advance": "1h", "scene": {"place": "Gate"}}),
                 rpc(2, "ledger_update", {"advance": "1h", "threads": [{"kind": "wish", "text": "no such kind"}]}),
                 rpc(3, "ledger_update", {"campaign": "../..", "advance": "1h"}), rpc(4, "ledger_read", {})]
        run = subprocess.run([sys.executable, str(SCRIPTS / "ledger_server.py")], input="\n".join(lines) + "\n", capture_output=True,
                             text=True, env=self.env, cwd=self.proj, timeout=20)
        got = {m["id"]: m["result"] for m in map(json.loads, run.stdout.splitlines())}
        self.assertFalse(got[1]["isError"])
        self.assertTrue(got[2]["isError"] and got[3]["isError"])
        self.assertIn("09:00", got[4]["content"][0]["text"])
        self.assertTrue((self.camp / "table_public.json").is_file())


if __name__ == "__main__":
    unittest.main()
