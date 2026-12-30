"""Seeded server for looking at the player page. demo.py <port> [combat|calm]"""
import sys, json, time, shutil, pathlib
from dm20_protocol.storage import DnDStorage
from dm20_protocol.models import *
from dm20_protocol.permissions import PermissionResolver
from dm20_protocol.claudmaster.pc_tracking import PCRegistry, MultiPlayerConfig
from dm20_protocol.party.server import start_party_server
port,mode=int(sys.argv[1]),sys.argv[2]
d=pathlib.Path(f'data{port}').resolve(); shutil.rmtree(d,ignore_errors=True); d.mkdir(parents=True)
st=DnDStorage(data_dir=d); st.create_campaign(name='Demo',description='x')
def ab(*v): return dict(zip(['strength','dexterity','constitution','intelligence','wisdom','charisma'],[AbilityScore(score=x) for x in v]))
A=Character(name="Osk D'Arvit",player_name='P1',character_class=CharacterClass(name='Fighter',level=3,hit_dice='d10'),race=Race(name='Dwarf'),abilities=ab(16,12,15,9,13,10),hit_points_max=28,hit_points_current=11,armor_class=18,
  conditions=['Prone'],skill_proficiencies=['Stealth','Athletics'],saving_throw_proficiencies=['STR','CON'],features=[Feature(name='Expertise: Stealth',source='x',description='x'),Feature(name='Second Wind',source='Fighter 1',description='Bonus Action: regain 1d10 + 3 HP.',uses_max=2,uses_used=1,recharge='short')])
B=Character(name='Mirelle Vane',player_name='P2',character_class=CharacterClass(name='Wizard',level=3,hit_dice='d6'),race=Race(name='Elf'),abilities=ab(8,14,13,17,12,11),hit_points_max=17,hit_points_current=17,armor_class=12,spell_slots={1:4,2:2},spell_slots_used={1:1},
  spells_known=[Spell(name='Fire Bolt',level=0,school='evocation',casting_time='Action',range=120,duration='Instantaneous',components=['V','S'],description='A mote of fire. 1d10 fire damage.'),Spell(name='Detect Magic',level=1,school='divination',casting_time='Action',range=0,duration='10 minutes',components=['V','S'],description='Sense magic within 30 feet.',concentration=True,ritual=True)])
for c in (A,B): st.add_character(c)
cd=st._split_backend._get_campaign_dir('Demo')
reg=PCRegistry(MultiPlayerConfig())
for c in (A,B): reg.register_pc(c.id,c.name)
srv=start_party_server(reg,PermissionResolver(),st,cd,host='127.0.0.1',port=port)
srv.mark_dm_active()
q,r=srv.action_queue,srv.response_queue
r.push({"narrative":"## The Salt Cellar\n\nRain has been at the shutters since noon. Inside, the cellar smells of brine and lamp oil, and the ledger-keeper, **Ansa Holm**, will not look at the third door.\n\n\"You're late,\" she says. \"He went down an hour ago. *Without* the lantern.\"\n\nThree ways on:\n\n- the **stair**, wet and unlit\n- the **drain**, wide enough for a dwarf\n- Ansa herself, who knows more than she's said"})
time.sleep(.02)
a=q.push(A.id,"I hold the lantern up to the third door and look at the hinges.\nAre they rusted, or have they been oiled?"); time.sleep(.02)
r.push({"action_id":a,"narrative":"Oiled, and lately. A thumb's width of clean steel shows where the door has swung more often than Ansa would like you to think.","private":{A.id:"You know that oil. It is **seal fat**, the kind your brother used on his boats."}}); q.resolve(a,{})
time.sleep(.02)
q.push(B.id,"I ask Ansa who oils it.",seen_by=[A.id] if mode=='calm' else None)
pub={"v":1,"place":"The Salt Cellar","time":"evening","day":3,"clock":"19:40","recap":"You came to Marrow Quay for a missing brother and found a town that locks its cellars from the outside.\n\nAnsa Holm agreed to talk if you kept the harbour watch out of it.",
"who":[{"name":"Osk D'Arvit","short":"Osk","side":"pc","at":"by the third door","xy":[5,3]},{"name":"Mirelle Vane","short":"Mirelle","side":"pc","at":"near the stair","xy":[2,5]},{"name":"Ansa Holm","short":"Ansa","side":"ally","at":"behind the counter","xy":[8,1]},{"name":"Drowned Hand 1","short":"DH","side":"foe","at":"in the drain mouth","xy":[9,6]},{"name":"Drowned Hand 2","short":"DH","side":"foe","at":"on the stair","xy":[1,7]}],
"map":{"w":12,"h":9,"features":[{"name":"counter","kind":"cover","x":7,"y":2,"w":4,"h":1},{"name":"stair","kind":"difficult","x":0,"y":6,"w":2,"h":3},{"name":"","kind":"wall","x":4,"y":0,"w":1,"h":3},{"name":"third door","kind":"door","x":4,"y":3,"w":1,"h":1},{"name":"drain","kind":"water","x":9,"y":6,"w":3,"h":2}]},
"threads":[{"kind":"goal","text":"Find Tam D'Arvit before the spring tide."},{"kind":"lead","text":"Someone oils the third door with seal fat."},{"kind":"promise","text":"You told Ansa the harbour watch won't hear about the cellar."}],
"closed":[{"kind":"lead","text":"The empty boat at the north steps","how":"it was Ansa's, not Tam's"}],
"known":[{"about":"Ansa Holm","facts":["Keeps the ledger at the Salt Cellar.","Afraid of the third door."]},{"about":"Tam","facts":["Osk's younger brother. Went down without a lantern."]}]}
(cd/'table_public.json').write_text(json.dumps(pub)); (cd/'party').mkdir(exist_ok=True); (cd/'party'/'settings.json').write_text(json.dumps({'show_posts':mode=='calm'}))
if mode=='combat': st.update_game_state(in_combat=True,combat_round=2,current_turn="Osk D'Arvit",initiative_order=[{"name":"Drowned Hand 1","initiative":19},{"name":"Osk D'Arvit","initiative":14},{"name":"Mirelle Vane","initiative":12},{"name":"Drowned Hand 2","initiative":7},{"name":"The Thing Below","initiative":3}])
print(json.dumps({"a":srv.token_manager.generate_token(A.id),"b":srv.token_manager.generate_token(B.id)}),flush=True)
pos=0; f=pathlib.Path(f'cmd{port}.jsonl'); f.write_text('')
while True:
    t=f.read_text()[pos:]
    for l in t.splitlines():
        c=json.loads(l)
        if 'turn' in c: st.update_game_state(current_turn=c['turn'],combat_round=c.get('round',2))
        elif 'hp' in c: st.update_character(A.id,hit_points_current=c['hp'])
        else: r.push(c)
    pos+=len(t); time.sleep(.1)
