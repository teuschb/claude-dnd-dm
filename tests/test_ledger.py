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
        for text, want in (("2h", 120), ("1d 6h", 1800), ("45 minutes", 45), ("1.5h", 90), ("round", 0), ("2h30m", 150), ("half an hour", 30), ("1 week", 7 * core.DAY), ("long rest", 480), ("an hour", 60), ("3 rounds", 0), ("2 hours and 10 min", 130)):
            self.assertEqual(core.parse_span(text), want, text)
        for bad in ("a while", "sometime", ""):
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
            self.up(release={"id": "h1", "answer": "hold on, thinking"})
        self.assertIn("declined. Now apply", " ".join(self.up(release={"id": "h1", "used": False, "answer": "no"})))
        self.assertEqual(self.led["holds"], [])

    def test_released_reaction_that_was_used_is_not_applied_as_is(self):
        self.up(hold={"pc": "Ana", "reaction": "Shield", "trigger": "arrow, 17 to hit", "pending": "7 piercing"})
        self.assertIn("USED Shield", " ".join(self.up(release={"id": "h1", "used": "true", "answer": "yes, Shield"})))

    def test_a_scout_goes_alone(self):
        self.up(scene={"place": "Mill"}, who=[{"name": "Ana", "side": "pc", "at": "door"}, {"name": "Teo", "side": "pc", "at": "yard"}])
        self.up(who=[{"name": "Teo", "place": "Secret vault", "at": "behind a tomb", "hidden": True}])
        view = core.public_view(self.led)
        self.assertEqual((view["place"], [w["name"] for w in view["who"]], view["own"][0]["place"]), ("Mill", ["Ana"], "Secret vault"))
        self.assertNotIn("vault", json.dumps({**view, "own": []}))
        self.assertIn("NOT HERE, at Secret vault", core.brief(self.led))
        self.up(who=[{"name": "Teo", "place": "", "at": "door"}])
        self.assertNotIn("NOT HERE", core.brief(self.led))

    def test_scene_moved_with_only_a_hidden_character_is_not_published(self):
        self.up(who=[{"name": "Ana", "side": "pc", "place": "Mill"}, {"name": "Teo", "side": "pc", "hidden": True}], scene={"place": "Vault"})
        self.up(who=[{"name": "Ana", "side": "pc", "place": "Mill"}])
        self.assertEqual(core.public_view(self.led)["place"], "")

    def test_rewording_a_place_keeps_the_fight(self):
        self.up(scene={"place": "Tower"}, map={"w": 9, "h": 9}, who=[{"name": "Ana", "side": "pc", "xy": [0, 0]}, {"name": "Orc", "side": "foe", "xy": [2, 0]}])
        self.up(scene={"place": "The tower"})
        self.up(scene={"place": "Tower, top floor"})
        self.assertIn("Orc", self.led["who"])
        self.up(scene={"place": "Tower, top floor", "new": True})
        self.assertNotIn("Orc", self.led["who"])

    def test_text_booleans_and_field_names(self):
        self.up(facts=[{"about": "Bo", "text": "is the spy", "public": "false"}],
                threads=[{"type": "promise", "text": "bring the key", "deadline": "+2h"}], who=[{"name": "Bo", "hidden": "false", "position": "bar"}])
        self.assertFalse(self.led["facts"][0]["public"] or self.led["who"]["Bo"]["hidden"])
        self.assertEqual((self.led["threads"][0]["kind"], self.led["threads"][0]["due"], self.led["who"]["Bo"]["at"]), ("promise", 600, "bar"))
        self.assertIn("no 'mood'", " ".join(self.up(who=[{"name": "Bo", "mood": "sour"}])))
        with self.assertRaises(core.LedgerError):
            self.up(facts=[{"about": "Bo", "text": "lies", "public": "maybe"}])

    def test_facts_about_someone_hidden_stay_private(self):
        self.up(who=[{"name": "Vex Marrow", "side": "foe", "hidden": True}], facts=[{"about": "dock", "text": "Vex Marrow owns it", "public": True}])
        self.assertNotIn("Vex", json.dumps(core.public_view(self.led)))

    def test_two_people_with_one_first_name(self):
        self.up(who=[{"name": "Mara Quill", "side": "pc"}, {"name": "Mara Stone", "side": "pc"}])
        with self.assertRaises(core.LedgerError):
            self.up(who=[{"name": "Mara", "at": "door"}])
        self.assertIn("Mara Stone [pc]", core.brief(self.led))

    def test_a_long_skip_is_one_scene_and_some_news(self):
        self.up(pressures=[{"name": "Grey", "every": "6h", "steps": ["one", "two", "three", "four"]}])
        self.up(advance="1d")
        owed = core.obligations(self.led)
        self.assertEqual(sum("SHOW NOW" in o for o in owed), 1)
        self.assertTrue(any("ALSO HAPPENED" in o and "one" in o for o in owed))

    def test_bonuses_count_expertise_and_alert(self):
        c = {"abilities": {"dexterity": {"score": 17}, "wisdom": {"score": 12}}, "classes": [{"level": 1}], "skill_proficiencies": ["Stealth", "Perception"],
             "features": [{"name": "Expertise: Stealth and Sleight of Hand"}, {"name": "Origin Feat: Alert"}]}
        self.assertEqual(core.bonuses(c), "initiative +5, Stealth +7, Perception +3")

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


class LongCampaign(unittest.TestCase):
    def test_what_does_not_fit_is_counted_and_the_scene_comes_first(self):
        led = core.empty()
        led["who"] = {"Corm Tarrow": {"side": "ally", "at": "the door", "seen": 0}}
        core.update(led, {"threads": [{"kind": "lead", "text": "Corm Tarrow knows a way down"}] +
                          [{"kind": "lead", "text": f"Old rumour number {i}"} for i in range(20)],
                          "facts": [{"about": ["Corm Tarrow"], "text": f"Corm fact {i}"} for i in range(14)]})
        led["meter"]["exchange"] = 9
        out = core.brief(led)
        self.assertIn("Corm Tarrow knows a way down", out)
        self.assertIn("12 more not listed", out)
        self.assertIn("4 older ones", out)
        self.assertIn("last updated 9 exchanges ago", out)
        self.assertIn("Old rumour number 3", core.recall(led, Path("/nowhere"), "everything"))

    def test_what_people_know_outlives_newer_trivia(self):
        led = core.empty()
        led["who"] = {"Edda": {"side": "other", "at": "here"}}
        core.update(led, {"facts": [{"about": ["Edda"], "text": "She has never seen the ring", "kind": "doesnt_know"}] +
                          [{"about": ["Edda"], "text": f"Trivia {i}"} for i in range(40)]})
        out = core.brief(led)
        self.assertIn("never seen the ring", out)
        self.assertIn("Trivia 39", out)

    def test_a_lookup_keeps_the_newest_and_finds_what_was_tidied_away(self):
        led = core.empty()
        core.update(led, {"facts": [{"about": ["Edda"], "text": f"Edda note {i:02d}"} for i in range(60)]})
        core.update(led, {"forget": [led["facts"][0]["id"]]})
        out = core.recall(led, Path("/nowhere"), "Edda")
        self.assertIn("Edda note 59", out)
        self.assertIn("35 older facts", out)
        self.assertRegex(out, "tidied away.*Edda note 00")
        self.assertNotIn("note 00", core.brief({**led, "who": {"Edda": {"side": "other"}}}))

    def test_a_fact_can_be_put_right(self):
        led = core.empty()
        core.update(led, {"facts": [{"about": ["Edda"], "text": "Edda is sixty"}]})
        ref = led["facts"][0]["id"]
        core.update(led, {"facts": [{"id": ref, "text": "Edda is fifty"}]})
        self.assertEqual([(f["id"], f["text"], f["about"]) for f in led["facts"]], [(ref, "Edda is fifty", ["Edda"])])

    def test_pronouns_stick_and_are_asked_for_once(self):
        led = core.empty()
        notes = core.update(led, {"who": [{"name": "Edda Roake", "side": "other"}]})
        self.assertIn("no pronouns on file", str(notes))
        core.update(led, {"who": [{"name": "Edda Roake", "pronouns": "she/her"}]})
        notes = core.update(led, {"who": [{"name": "Edda Roake", "at": "the door"}]})
        self.assertNotIn("pronouns", str(notes))
        self.assertIn("(she/her) [other]", core.brief(led))
        core.update(led, {"gone": ["Edda Roake"]})
        self.assertIn("Edda she/her", core.brief(led))
        self.assertNotIn("Edda", json.dumps(core.public_view(led)))
        self.assertNotIn("no pronouns", str(core.update(led, {"who": [{"name": "Edda Roake", "side": "other"}]})))

    def test_expertise_named_in_a_description(self):
        c = {"abilities": {"wisdom": {"score": 18}, "intelligence": {"score": 14}}, "classes": [{"level": 3}],
             "skill_proficiencies": ["Religion", "History"],
             "features": [{"name": "Lore", "description": "Two of: Arcana, History, Religion (Religion, Arcana). You have Expertise in those two skills."}]}
        self.assertIn("Religion +6", core.bonuses(c))
        self.assertIn("History +4", core.bonuses(c))


class Dice(unittest.TestCase):
    def test_wrong_sums_and_unrolled_numbers(self):
        rolls = hooks.Rolls(['{"total":12,"result":"1d20 (7) + 5 = `12`"}', '{"results":[{"expression":"2d20kh1-1","result":"2d20kh1 (13, ~~3~~) - 1 = `12`"}]}'])
        for bad in ("Stealth check: 6 + 3 = 10", "Stealth check: 20 + 5 = 25", "Attack: 5 + 3 = 8", "**Stealth: 24**", "a natural 20!",
                    "Perception check: 3 - 1 = 2"):
            self.assertTrue(hooks.dice_problems(bad, rolls), bad)
        for fine in ("Stealth check: 7 + 5 = 12", "**Stealth: 12** (7 + 5)", "Stealth: 7 + 5 + 3 = 15", "Deception: 13 - 1 = 12",
                     "**Stealth: 12**", "Passive Perception: 14", "Perception: 60 ft"):
            self.assertFalse(hooks.dice_problems(fine, rolls), fine)
        self.assertFalse(hooks.dice_problems("You pay 6 + 3 = 9 gold", rolls))

    def test_damage_to_hit_and_asides(self):
        rolls = hooks.Rolls(['{"result":"1d20 (15) + 5 = `20`"}', '{"result":"1d8 (4) + 3 = `7`"}', '{"result":"2d6 (5, 6) = `11`"}'])
        for fine in ("Damage: 4 + 3 = 7", "Damage: 7", "20 to hit, 7 damage", "**Damage: 4 + 3, plus 11 Sneak Attack = 18**", "Damage: 5, halved",
                     "Athletics: 15 (other die 6) + 5 = 20", "Athletics: 15 + 3 + 2 (Guidance) = 20"):
            self.assertFalse(hooks.dice_problems(fine, rolls), fine)
        for bad in ("Damage: 9 + 3 = 12", "Damage: 4 + 3 = 8", "17 to hit", "Athletics: 12 (other die 6) + 5 = 17"):
            self.assertTrue(hooks.dice_problems(bad, rolls), bad)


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

    def test_a_scene_the_player_never_saw_is_asked_for(self):
        self.load()
        led = core.load(self.camp)
        core.update(led, {"scene": {"place": "The square"}}, self.camp)
        core.save(self.camp, led)
        self.hook("ledger_hooks.py", "prompt", prompt="I step out")
        self.assertEqual(self.hook("ledger_hooks.py", "stop", last_assistant_message="Your move.").stdout, "")  # nothing happened
        led = core.load(self.camp)
        core.update(led, {"advance": "5m", "facts": [{"about": ["Edda"], "text": "Edda offered a seat on the cart"}]}, self.camp)
        core.save(self.camp, led)
        out = json.loads(self.hook("ledger_hooks.py", "stop", last_assistant_message="Your move.").stdout)
        self.assertEqual(out["decision"], "block")
        self.assertEqual(self.hook("ledger_hooks.py", "stop", last_assistant_message="Your move.", stop_hook_active=True).stdout, "")
        self.assertEqual(self.hook("ledger_hooks.py", "stop", last_assistant_message="Edda stands over you with a lantern. " * 3).stdout, "")

    def test_an_unrolled_number_is_put_right_at_once_and_old_rolls_expire(self):
        self.load()
        core.save(self.camp, core.empty())
        self.hook("ledger_hooks.py", "prompt", prompt="I climb")
        self.hook("ledger_hooks.py", "roll", tool_name="mcp__plugin_dnd-dm_d20-mcp__roll", tool_input={"expression": "1d20+5"},
                  tool_response={"result": "1d20 (12) + 5 = `17`"})
        def said(text, **more):
            return self.hook("ledger_hooks.py", "stop", last_assistant_message=text + " You are over the wall and the yard is dark and quiet below.", **more).stdout
        self.assertEqual(said("Athletics: 12 + 5 = 17."), "")
        self.assertEqual(json.loads(said("Athletics: 14 + 5 = 19."))["decision"], "block")
        self.assertEqual(said("Athletics: 14 + 5 = 19.", stop_hook_active=True), "")
        self.hook("ledger_hooks.py", "prompt", prompt="on")
        self.assertEqual(said("Athletics: 12 + 5 = 17."), "")
        self.hook("ledger_hooks.py", "prompt", prompt="on again")
        self.assertIn("block", said("Athletics: 12 + 5 = 17."))

    def test_the_player_is_not_asked_to_play_someone_else(self):
        self.load()
        me = self.pc()
        first = me.split()[0]
        led = core.empty()
        led["who"] = {me: {"side": "pc"}, "Corm Tarrow": {"side": "ally"}, "Posy " + me.split()[-1]: {"side": "ally"}}
        core.save(self.camp, led)
        scene = " The yard is dark and quiet, and somebody is coming up the stair with a lamp."
        def solo(text, **more):
            return self.hook("ledger_hooks.py", "stop", last_assistant_message=text + scene, **more).stdout
        for bad in ("What does Corm do?", "What does **Corm Tarrow** do next?", "**Corm, you're up.**", "It's Corm's turn. What does he do?",
                    "Posy: what do you do?", f"What does Posy {me.split()[-1]} say?"):
            self.assertIn("is yours", solo(bad), bad)
            self.assertEqual(solo(bad, stop_hook_active=True), "")
        for fine in (f"What does {first} do?", "What do you do?", "What do you and Corm do?", '"What does Corm do?" she asks.', "It reaches for Corm, what do you do?",
                     "What does Corm want from you?", f"**{first}, you're up.**", "Corm's turn: he swings and misses."):
            self.assertEqual(solo(fine), "", fine)
        def party(text):
            return self.hook("ledger_hooks.py", "dice", tool_name=DM20 + "party_push", tool_input={"narrative": text})
        self.assertEqual(party("What does Corm do?").returncode, 2)
        self.assertEqual(party(f"What does {first} do?").returncode, 0)
        self.assertIn("You decide for everyone else", core.brief(core.load(self.camp), self.camp))
        led = core.load(self.camp)
        core.update(led, {"who": [{"name": "Corm Tarrow", "player_runs": True}]}, self.camp)
        core.save(self.camp, led)
        self.assertEqual(solo("What does Corm do?"), "")
        self.assertEqual(party("What does Corm do?").returncode, 0)

    def test_a_newer_post_stops_the_answer_to_the_old_one(self):
        self.load()
        core.save(self.camp, core.empty())
        pid = core.characters(self.camp)[self.pc()]["id"]
        (self.camp / "party").mkdir(exist_ok=True)
        log = self.camp / "party" / "actions.jsonl"
        old = {"id": "a1", "player_id": pid, "text": "I dive in", "status": "pending"}
        rows = [old, {**old, "status": "processing"}]
        log.write_text("\n".join(map(json.dumps, rows)))
        def send(**given):
            return self.hook("ledger_hooks.py", "crossed", tool_name=DM20 + "party_resolve_action", tool_input=given)
        self.assertEqual(send(action_id="a1", narrative="Down you go.").returncode, 0)
        rows.append({"id": "a2", "player_id": pid, "text": "I face the crab", "status": "pending"})
        log.write_text("\n".join(map(json.dumps, rows)))
        self.assertEqual(send(action_id="a1", narrative="").returncode, 0)  # clearing an old post is fine
        blocked = send(action_id="zz", narrative="", private_messages=json.dumps({pid: "Down you go."}))
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("I face the crab", blocked.stderr)
        self.assertEqual(send(action_id="a1", narrative="Down you go.").returncode, 0)  # said once
        other = next(n for n in core.characters(self.camp) if n != self.pc())
        rows.append({"id": "a3", "player_id": core.characters(self.camp)[other]["id"], "text": "I run", "status": "pending"})
        log.write_text("\n".join(map(json.dumps, rows)))
        self.assertEqual(send(action_id="a1", narrative="Down you go.").returncode, 0)   # doesn't speak of them
        self.assertIn("I run", send(action_id="a1", narrative=f"Down you go. {other}, what do you do?").stderr)
        rows.pop()
        log.write_text("\n".join(map(json.dumps, rows)))
        out = self.hook("ledger_hooks.py", "pop", tool_response={"result": json.dumps({"action": rows[-1]})})
        self.assertIn("CROSSED POSTS", out.stdout)
        self.assertIn("I dive in", out.stdout)

    def test_campaign_is_filled_in(self):
        self.assertEqual(self.hook("ledger_hooks.py", "campaign", tool_input={"advance": "1h"}).returncode, 2)
        self.load()
        out = json.loads(self.hook("ledger_hooks.py", "campaign", tool_input={"advance": "1h"}).stdout)
        self.assertEqual(out["hookSpecificOutput"]["updatedInput"], {"advance": "1h", "campaign": self.camp.name})

    def test_server_keeps_the_good_parts_and_names_the_bad(self):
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
        self.assertIn("NOT SAVED: threads", got[2]["content"][0]["text"])
        self.assertTrue(got[3]["isError"])
        self.assertIn("10:00", got[4]["content"][0]["text"])
        self.assertTrue((self.camp / "table_public.json").is_file())


if __name__ == "__main__":
    unittest.main()
