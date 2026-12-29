#!/usr/bin/env python3
"""Rebuild the starter adventure's campaign files with a real dm20 (maintainers only).

    <dm20 checkout>/.venv/bin/python tools/build_starter.py

Everything the game server owns (campaign, characters, NPCs, locations, the quest) is made
with dm20's own tools, and the ledger with ledger_core, so the shipped files are what those
programs would have written. The prose (CAMPAIGN_ARC.md, setting.md, starter.json) is edited
by hand in plugin/adventures/the-third-bell/.
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
OUT = PLUGIN / "adventures" / "the-third-bell"
work = Path(tempfile.mkdtemp())
shutil.copytree(PLUGIN / "rulebook_cache", work / "rulebook_cache")
os.environ["DM20_STORAGE_DIR"] = str(work)
os.environ["DM20_GLOBAL_RULEBOOK"] = "srd-2024"
os.environ["DM20_DEFAULT_OVERLAYS"] = os.pathsep.join(
    str(PLUGIN / "templates/rulebooks/custom" / f"srd_2024_{n}.json") for n in ("species_corrections", "class_progression", "feats", "spells"))
sys.path.insert(0, str(PLUGIN / "scripts"))
os.chdir(work)
import ledger_core as core  # noqa: E402
from dm20_protocol import main as m  # noqa: E402

starter = json.loads((OUT / "starter.json").read_text())
name = starter["name"]


def call(tool, **kw):
    out = getattr(m, tool).fn(**kw)
    out = getattr(out, "content", out)
    print(f"[{tool}] {str(out)[:1500]}" + (" OPEN" + str(out).split("STILL OPEN", 1)[1][:200] if "STILL OPEN" in str(out) else ""))


call("create_campaign", name=name, description=starter["summary"], setting="Marrow Quay, a harbour town. See setting.md.", rules_version="2024")

PCS = [
    dict(name="Brannoch Hale", character_class="Fighter", race="Dwarf", background="Soldier",
         ability_assignments={"strength": 15, "dexterity": 12, "constitution": 14, "intelligence": 8, "wisdom": 13, "charisma": 10},
         background_bonuses={"strength": 2, "constitution": 1}, skills=["Perception", "Survival"], kit="A",
         description="Grey-bearded, broad, unhurried. Keeps his boots better than his temper.",
         bio="Twenty years a soldier, home for the salt season to see his sister Orla. He arrived two days after she walked into the harbour in her nightshirt, awake as you please, according to the one person who saw."),
    dict(name="Teasel Underbough", character_class="Rogue", race="Halfling", background="Criminal",
         ability_assignments={"strength": 8, "dexterity": 15, "constitution": 13, "intelligence": 14, "wisdom": 12, "charisma": 10},
         background_bonuses={"dexterity": 2, "constitution": 1}, skills=["Perception", "Investigation", "Acrobatics", "Deception"], kit="A",
         description="Small, quick, well-mended coat with too many pockets.",
         bio="Teasel opens things. Her cousin Posy sells what's inside. Posy went ahead to Marrow Quay with both their shares, sixty gold, and hasn't been seen for five nights. Teasel has decided to be angry until she knows whether to be something else."),
    dict(name="Sister Ione Marsh", character_class="Cleric", race="Human", background="Acolyte",
         ability_assignments={"strength": 13, "dexterity": 10, "constitution": 14, "intelligence": 8, "wisdom": 15, "charisma": 12},
         background_bonuses={"wisdom": 2, "charisma": 1}, skills=["Medicine", "Persuasion"], kit="A",
         spells=["Guidance", "Sacred Flame", "Thaumaturgy", "Light", "Spare the Dying", "Mending", "Bless", "Cure Wounds", "Healing Word", "Shield of Faith", "Sanctuary"],
         description="Thirty, sunburnt, sleeves rolled up. Laughs at the wrong moment and knows it.",
         bio="A foundling left on a chapel step. Father Aldous Marsh raised her and gave her his name. His last letter said there was something wrong with the new bell and that he meant to see about it. That was nine days ago."),
    dict(name="Cael Verrin", character_class="Wizard", race="Elf", background="Sage",
         ability_assignments={"strength": 8, "dexterity": 14, "constitution": 13, "intelligence": 15, "wisdom": 12, "charisma": 10},
         background_bonuses={"intelligence": 2, "constitution": 1}, skills=["Investigation", "Insight"], kit="A",
         spells=["Light", "Mage Hand", "Ray of Frost", "Fire Bolt", "Minor Illusion", "Prestidigitation", "Detect Magic", "Mage Armor", "Magic Missile", "Shield", "Sleep", "Feather Fall", "Find Familiar"],
         description="Ink on his cuffs, never quite awake. Counts under his breath.",
         bio="Raised inland by a family that wouldn't say where the name Verrin came from. For ten nights he has dreamed of a woman counting to seven, and of a town he had to look up on a map."),
]
for pc in PCS:
    call("create_character", class_level=1, ability_method="standard_array", **{
        k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in pc.items()})

# The choices create_character leaves open, made here so play starts at once.
def feat(name, source, text):
    return {"name": name, "source": source, "description": text}


call("update_character", name_or_id="Brannoch Hale", armor_class=17, add_features=json.dumps([
    feat("Stonecunning", "Dwarf", "Bonus Action: Tremorsense 60 ft. for 10 minutes while on stone. Proficiency Bonus (2) uses per Long Rest."),
    feat("Fighting Style: Defense", "Fighter", "+1 AC while wearing armor (counted in his AC of 17)."),
    feat("Mastery: Greatsword (Graze)", "Fighter", "On a miss, deal Strength modifier (3) slashing damage anyway."),
    feat("Mastery: Flail (Sap)", "Fighter", "A target hit has Disadvantage on its next attack roll before your next turn."),
    feat("Mastery: Javelin (Slow)", "Fighter", "A target hit and damaged has its Speed reduced by 10 feet until your next turn.")]))
call("update_character", name_or_id="Brannoch Hale", add_tool_proficiencies=json.dumps(["Dice Set"]))
call("add_item_to_character", character_name_or_id="Brannoch Hale", item_name="Dice Set (bone, slightly unfair)", item_type="misc")
call("update_character", name_or_id="Teasel Underbough", add_features=json.dumps([
    feat("Expertise: Stealth and Sleight of Hand", "Rogue", "Double proficiency bonus (+4): Stealth +7, Sleight of Hand +7."),
    feat("Mastery: Shortsword (Vex)", "Rogue", "After a hit that deals damage, Advantage on your next attack against that target before the end of your next turn."),
    feat("Mastery: Dagger (Nick)", "Rogue", "The extra Light-weapon attack is part of the Attack action instead of a Bonus Action.")]))
call("update_character", name_or_id="Sister Ione Marsh", add_skill_proficiencies=json.dumps(["Perception"]), add_features=json.dumps([
    feat("Divine Order: Thaumaturge", "Cleric", "One extra cantrip (Light), and +2 to Arcana and Religion checks (Wisdom modifier, minimum 1; +3)."),
    feat("Origin Feat: Alert", "Human (Versatile)", "Add Proficiency Bonus to Initiative (+2 in all); after rolling, may swap Initiative with a willing ally."),
    feat("Magic Initiate (Cleric)", "Acolyte", "Spare the Dying and Mending, plus Sanctuary: once per Long Rest without a slot, or with one.")]))
call("update_character", name_or_id="Cael Verrin", add_skill_proficiencies=json.dumps(["Perception"]), add_features=json.dumps([
    feat("Elven Lineage: High Elf", "Elf", "Knows Prestidigitation; may swap it for another Wizard cantrip after a Long Rest."),
    feat("Magic Initiate (Wizard)", "Sage", "Fire Bolt and Minor Illusion, plus Find Familiar: once per Long Rest without a slot, or with one."),
    feat("Spellbook", "Wizard", "Detect Magic, Feather Fall, Mage Armor, Magic Missile, Shield, Sleep. Four are prepared each day: Mage Armor, Magic Missile, Shield, Sleep today. Detect Magic can be cast as a ritual from the book.")]))

cael = m.storage.get_character("Cael Verrin")  # in the book, not prepared today
for spell in cael.spells_known:
    spell.prepared = spell.name not in ("Detect Magic", "Feather Fall")
m.storage.update_character(cael.id, spells_known=cael.spells_known)

NPCS = [
    ("Pim Sallow", "A boy of nine (he/him) with wet sleeves who counts things out loud.", "Has watched all five walk into the sea from his window (Orla Hale, Finch Tarrow, Father Aldous, Lis Verrin, Posy Underbough) and told no one, because nobody asked. Will follow the characters if told not to.", "Human", "netmaker's son", "Harbour steps", "friendly"),
    ("Jory Sallow", "Pim's father (he/him), a big quiet netmaker.", "Called on day 1. Remembers a woman's voice counting, and 'a room under the salt, and all of them breathing'. Will go again the next night the bell calls his name unless SALLOW is struck off or he can't hear.", "Human", "netmaker", "Harbour steps", "neutral"),
    ("Edda Roake", "The harbourmaster (she/her), fifties, brisk, a child's scarf under her coat.", "Raised the bell ten nights ago because a voice in the fog promised her drowned son Wil back. Paid the divers forty gold herself. Knows people are being taken; tells herself they'll be returned with him. Has NOT seen the seventh name, ROAKE, under the barnacles. Obvious questions: 'The bell guides the boats.' 'People leave towns.' About Wil: 'He's coming home.'", "Human", "harbourmaster", "Harbour tower", "neutral"),
    ("Corm Tarrow", "The night watchman (he/him), thirty, a lantern he holds too tight.", "Strikes two at 22:00 and hears three, with the rope still in his hand. His brother Finch was taken. Edda told him to say nothing. Has seen a light behind the salt-works grate at low water. Kindness opens him; threats make him stammer and lie. Guard statistics.", "Human", "night watchman", "Harbour tower", "neutral"),
    ("Nan Verrin", "The net-mender (she/her), eighty, deaf as a post and delighted by company.", "A Verrin by marriage. Knows the founders' rhyme and six of the names (the seventh was hacked off the stone and nobody would say why) and will recite it to anyone who writes the question down or lets her read their lips. Being deaf, she never feels the bell. Remembers her husband's grandmother washing chapel mud out of her skirts the night they sank it.", "Human", "net-mender", "The Dry Dog", "friendly"),
    ("Barrow", "Nan's mastiff (he). Sneezes.", "Mastiff statistics. Growls at the salt works and will track a sleeper from a piece of clothing.", "Mastiff", "dog", "The Dry Dog", "friendly"),
    ("Mother Skerry", "A patient voice in the fog.", "Sea Hag statistics, 52 HP; loses 7 for each sleeper woken. She kept the storms off for ninety years and was never paid. She keeps the letter of any bargain. She lied once: Wil Roake drowned and she doesn't have him. She'll admit it if asked in so many words.", "Sea hag", "creditor", "The Salt Room", "hostile"),
]
for n, desc, bio, race, job, loc, att in NPCS:
    call("create_npc", name=n, description=desc, bio=bio, race=race, occupation=job, location=loc, attitude=att)

PLACES = [
    ("Harbour steps", "landing", "Twenty worn steps from the square down into the harbour. A lamp on a bracket, mooring rings, a skiff.", ["mooring rope coiled at the top", "oil lamp on an iron bracket", "skiff with a boathook"], "High water at 10:00 and 22:00, low at 04:00 and 16:00."),
    ("The Dry Dog", "inn", "The inn on the square. Chowder, low beams, and a wall where people pin what the missing left behind.", ["the wall of the missing", "founders' stone in the square outside: six worn names, a seventh hacked out"], "Rooms 5 sp. Nan Verrin has the corner by the fire."),
    ("Harbour tower", "tower", "The harbourmaster's office below, forty steps, and the bell above.", ["the bell, seven names round its lip", "Edda's account book", "a small coat on a hook"], "South side of the square. Locked at night (DC 12). Striking off a name wakes that sleeper."),
    ("The salt works", "works", "White heaps, a boarded pump-house, and a cellar with a grate in its floor.", ["brine pool", "sluice wheel", "wet footprints that go in and don't come out"], "Half a mile west along the shore. The grate is clear at 04:00 and 16:00 for two hours."),
    ("The Salt Room", "cave", "A pale cave under the salt works, with a black pool.", ["seven shelves of salt", "a chair"], "DM only until found. Floods to the shoulder at high water."),
    ("The drowned chapel", "ruin", "A roofless chapel out on the mud, reachable at low water.", ["the pit the bell came out of", "a broken chisel"], "Father Aldous's chisel, matching the half-struck MARSH on the bell."),
]
for n, t, d, feats, notes in PLACES:
    call("create_location", name=n, location_type=t, description=d, notable_features=feats, notes=notes)
call("create_quest", title="The Third Bell", description="The watch strikes two. Something strikes a third, and people walk into the sea.",
     giver="Pim Sallow", objectives=["Learn who strikes the third bell", "Find the missing"], reward="The thanks of a town, and what you do with the truth")
call("update_game_state", current_location="Harbour steps, Marrow Quay", notes="Opening not yet played. See CAMPAIGN_ARC.md section 2.")

src = work / "campaigns" / name
data = OUT / "campaign"
shutil.rmtree(data, ignore_errors=True)
shutil.copytree(src, data, ignore=shutil.ignore_patterns("rulebooks", "party", "events*"))

led = core.empty()
core.update(led, {"set_time": "day 1 22:00"})
core.update(led, {
    "scene": {"place": "The harbour steps", "question": "Does the sea get Jory Sallow?", "exits": ["up to the square", "along the harbour wall"]},
    "map": {"w": 9, "h": 8, "features": [
        {"name": "steps", "kind": "stairs", "x": 2, "y": 1, "w": 5, "h": 2}, {"name": "harbour", "kind": "water", "x": 0, "y": 3, "w": 9, "h": 5},
        {"name": "lamp", "kind": "cover", "x": 7, "y": 1}, {"name": "skiff", "kind": "cover", "x": 0, "y": 4, "w": 1, "h": 2}]},
    "who": [{"name": "Jory Sallow", "side": "other", "at": "belt-deep, walking out", "xy": [4, 4], "doing": "walking into the sea, asleep"},
            {"name": "Pim Sallow", "side": "ally", "at": "hanging on to his father's coat", "xy": [4, 3]},
            {"name": "Drowned Hand", "side": "foe", "at": "under the water beyond Jory", "xy": [5, 7], "hidden": True}],
    "pressures": [
        {"name": "tide", "every": "1d", "first": "day 2 22:00", "steps": [
            "22:00, high water, the third stroke: Jory Sallow gets up again if he can hear it and SALLOW is still on the bell. If he's safe, the seventh name is called instead: Edda Roake comes down the tower stair in her nightshirt, a child's coat in her arms, smiling.",
            "22:00, spring tide: the harbour goes flat and silent, the shelves in the Salt Room empty, and seven shells are left on the harbour steps."]},
        {"name": "office", "every": "6h", "first": "day 2 09:00", "steps": [
            "A notice in Edda Roake's hand on every door in the square: curfew at the tenth hour, and the tower closed for repairs.",
            "Two dockhands are following the characters, badly. One of them apologises.",
            "Edda comes to them in person, alone, wearing the child's scarf. She offers fifty gold to be on the morning boat, and she can't quite meet anyone's eye.",
            "New chain on the tower door, and Corm is no longer on it. Edda has taken the watch herself. (If Edda was called and lost: Corm has, and he's shaking.)"]},
        {"name": "low", "every": "12h", "first": "day 2 04:00", "steps": [
            "Low water, 04:00 for two hours: the cellar grate at the salt works stands clear, and someone sees a light behind it.",
            "Low water again, two hours: the grate is clear, and there is singing, very faint, in sevens.",
            "Low water: the grate is clear. Barrow won't go near it.",
            "The last low water before the spring tide. Two hours."]}],
    "facts": [
        {"about": ["Drowned Hand", "Drowned Hands"], "kind": "reskin", "text": "Sailors long dead, rope for hair, reaching. Zombie statistics with Swim 20 ft. They want whoever was called and ignore anyone who doesn't block them."},
        {"about": ["Mother Skerry"], "kind": "detail", "text": "Loses 7 HP for each sleeper woken (an action beside them, their name aloud). Whoever she drops to 0 is stable and asleep, not dying."},
        {"about": ["Edda Roake", "bell"], "kind": "doesnt_know", "text": "Edda doesn't know the seventh name on the bell is ROAKE. Seeing it breaks her."},
        {"about": ["Edda Roake"], "kind": "knows", "text": "Edda knows the bell takes people and believes her son Wil will be given back for it."},
        {"about": ["Nan Verrin"], "kind": "detail", "text": "Deaf: speech gets nowhere unless she can see lips or read it. She answers at full volume."},
        {"about": ["Corm Tarrow", "third bell"], "kind": "knows", "text": "Corm strikes two and hears a third with the rope still in his hand. Seen a light behind the salt-works grate at low water. Told to keep quiet."},
        {"about": ["bell", "names", "founders"], "kind": "detail", "text": "On the bell: HALE, TARROW, MARSH (half chiselled off), VERRIN, UNDERBOUGH, SALLOW, and ROAKE under barnacles. The founders' stone and Nan give only six; players learn the seventh from the bell itself, or when Edda is called."}],
    "recap": "Marrow Quay, a harbour town in the fog. Ten nights ago the harbourmaster hung an old bell in the tower. People have been going missing since.",
})
(OUT / "campaign" / core.LEDGER).write_text(json.dumps(led, indent=1, ensure_ascii=False) + "\n")
print("map:\n" + core.ascii_map(led))
shutil.rmtree(work)
print(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()))
