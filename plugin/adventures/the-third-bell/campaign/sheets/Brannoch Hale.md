---
# System
dm20_id: jCddrPcT
dm20_version: 25
dm20_last_sync: "2026-12-29T18:16:10"

# Identity
name: Brannoch Hale
player: null
class: Fighter
level: 1
subclass: null
race: Dwarf
subrace: null
background: Soldier
alignment: null
experience_points: 0

# Abilities
strength: 17
dexterity: 12
constitution: 15
intelligence: 8
wisdom: 13
charisma: 10

# Combat
armor_class: 17
hit_points_max: 13
hit_points_current: 13
temporary_hit_points: 0
speed: 30
hit_dice_type: d10
hit_dice_remaining: 1d10
inspiration: false

# Proficiencies
skill_proficiencies: [Athletics, Intimidation, Perception, Survival]
saving_throw_proficiencies: [STR, CON]
tool_proficiencies: []
languages: []

# Spellcasting
spellcasting_ability: null
spell_slots: {}
spell_slots_used: {}
spells_known: []

# Equipment
equipment:
  weapon_main:
    id: GC45xbCH
    name: Greatsword
    description: null
    quantity: 1
    weight: 6.0
    value: null
    item_type: weapon
    properties:
      damage: 2d6 slashing
      properties:
      - Heavy
      - Two-Handed
      range:
        normal: 5
      category: Martial Melee
  weapon_off: null
  armor:
    id: zim2xuHm
    name: Chain Mail
    description: null
    quantity: 1
    weight: 55.0
    value: null
    item_type: armor
    properties:
      armor_category: Heavy
      armor_class:
        base: 16
        dex_bonus: false
        max_bonus: 0
  shield: null
inventory:
- id: baW3ZpfV
  name: Flail
  description: null
  quantity: 1
  weight: 2.0
  value: null
  item_type: weapon
  properties:
    damage: 1d8 bludgeoning
    range:
      normal: 5
    category: Martial Melee
- id: e6LSLXnH
  name: Javelin
  description: null
  quantity: 8
  weight: 2.0
  value: null
  item_type: weapon
  properties:
    damage: 1d6 piercing
    properties:
    - Thrown
    range:
      normal: 5
    category: Simple Melee
- id: PfLTqnqn
  name: Dungeoneer's Pack
  description: null
  quantity: 1
  weight: 55.0
  value: null
  item_type: misc
  properties: {}
- id: 9twjnERg
  name: Spear
  description: null
  quantity: 1
  weight: 2.0
  value: null
  item_type: weapon
  properties:
    damage: 1d6 piercing
    properties:
    - Thrown
    - Versatile
    range:
      normal: 5
    category: Simple Melee
- id: spv9wdv5
  name: Shortbow
  description: null
  quantity: 1
  weight: 2.0
  value: null
  item_type: weapon
  properties:
    damage: 1d6 piercing
    properties:
    - Ammunition
    - Two-Handed
    range:
      normal: 80
      long: 320
    category: Simple Ranged
- id: AEVpJWLp
  name: Arrows
  description: null
  quantity: 20
  weight: 1.0
  value: null
  item_type: ammunition
  properties: {}
- id: JvAp9jbD
  name: Healer's Kit
  description: null
  quantity: 1
  weight: 3.0
  value: null
  item_type: misc
  properties: {}
- id: kbqnstM7
  name: Quiver
  description: null
  quantity: 1
  weight: 1.0
  value: null
  item_type: misc
  properties: {}
- id: sU5qTTbf
  name: Traveler's Clothes
  description: null
  quantity: 1
  weight: 4.0
  value: null
  item_type: misc
  properties: {}
- id: 2rJiUHqx
  name: Gold Pieces
  description: null
  quantity: 18
  weight: null
  value: 1 gp
  item_type: currency
  properties: {}
- id: nXJvFbsd
  name: Dice, bone, slightly unfair
  description: null
  quantity: 1
  weight: null
  value: null
  item_type: misc
  properties: {}

# Features
features_and_traits: [Darkvision (120 ft.), Dwarven Resilience, Dwarven Toughness, Stonecunning, "Origin Feat: Savage Attacker", Fighting Style, Second Wind, Weapon Mastery]
features:
- name: Darkvision (120 ft.)
  source: Dwarf
  description: You have Darkvision with a range of 120 feet.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Dwarven Resilience
  source: Dwarf
  description: You have Resistance to Poison damage. You also have Advantage on saving
    throws you make to avoid or end the Poisoned condition.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Dwarven Toughness
  source: Dwarf
  description: Your Hit Point maximum increases by 1, and it increases by 1 again
    whenever you gain a level.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Stonecunning
  source: Dwarf
  description: 'As a Bonus Action, you gain Tremorsense with a range of 60 feet for
    10 minutes. You must be on a stone surface or touching a stone surface to use
    this Tremorsense. The stone can be natural or worked.

    You can use this Bonus Action a number of times equal to your Proficiency Bonus,
    and you regain all expended uses when you finish a Long Rest.'
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Origin Feat: Savage Attacker'
  source: Soldier
  description: 'Origin Feat

    Once per turn on a weapon hit, roll the weapon''s damage dice twice and use either
    result.'
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Fighting Style
  source: Fighter 1
  description: Gain a Fighting Style feat of your choice (Defense recommended); replaceable
    with a different Fighting Style feat on any level-up.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Second Wind
  source: Fighter 1
  description: As a Bonus Action, regain 1d10 + your Fighter level HP. 2 uses (regain
    one on Short Rest, all on Long Rest; more uses at higher levels per the table).
  level_gained: 1
  uses_max: 2
  uses_used: 0
  recharge: long
  short_rest_regain: 1
- name: Weapon Mastery
  source: Fighter 1
  description: Use the mastery property of three kinds of Simple or Martial weapons
    of your choice; change one choice on a Long Rest. More kinds at higher levels
    per the table.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Fighting Style: Defense'
  source: Fighter
  description: +1 AC while wearing armor (counted in his AC of 17).
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Mastery: Greatsword (Graze)'
  source: Fighter
  description: On a miss, deal Strength modifier (3) slashing damage anyway.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Mastery: Flail (Sap)'
  source: Fighter
  description: A target hit has Disadvantage on its next attack roll before your next
    turn.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Mastery: Javelin (Slow)'
  source: Fighter
  description: A target hit and damaged has its Speed reduced by 10 feet until your
    next turn.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null

# Conditions
conditions: []
active_effects: []

# Text
description: Grey-bearded, broad, unhurried. Keeps his boots better than his temper.
bio: Twenty years a soldier, home for the salt season to see his sister Orla. He arrived two days after she walked into the harbour in her nightshirt, awake as you please, according to the one person who saw.
notes: ""

# Creation
creation_rolls: null
---
# Brannoch Hale

> *Level 1 Fighter Dwarf*
> **Player:** N/A | **Background:** Soldier | **Alignment:** N/A

---

## Ability Scores

| STR | DEX | CON | INT | WIS | CHA |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **17** (+3) | **12** (+1) | **15** (+2) | **8** (-1) | **13** (+1) | **10** (+0) |

## Combat

| AC | HP | Temp HP | Speed | Prof. Bonus | Hit Dice | Inspiration |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 17 | 13/13 | 0 | 30 ft | +2 | 1d10 | No |

## Skills & Proficiencies

**Saving Throws:** STR, CON

**Skills:** Athletics, Intimidation, Perception, Survival

## Equipment

- **Weapon Main:** Greatsword
- **Armor:** Chain Mail

### Inventory

| Item | Qty | Type | Weight | Value |
|------|:---:|------|:------:|------:|
| Flail | 1 | weapon | 2.0 lb | — |
| Javelin | 8 | weapon | 2.0 lb | — |
| Dungeoneer's Pack | 1 | misc | 55.0 lb | — |
| Spear | 1 | weapon | 2.0 lb | — |
| Shortbow | 1 | weapon | 2.0 lb | — |
| Arrows | 20 | ammunition | 1.0 lb | — |
| Healer's Kit | 1 | misc | 3.0 lb | — |
| Quiver | 1 | misc | 1.0 lb | — |
| Traveler's Clothes | 1 | misc | 4.0 lb | — |
| Gold Pieces | 18 | currency | — | 1 gp |
| Dice, bone, slightly unfair | 1 | misc | — | — |

## Features & Traits

- **Darkvision (120 ft.)** (*Dwarf*) — You have Darkvision with a range of 120 feet.
- **Dwarven Resilience** (*Dwarf*) — You have Resistance to Poison damage. You also have Advantage on saving throws y...
- **Dwarven Toughness** (*Dwarf*) — Your Hit Point maximum increases by 1, and it increases by 1 again whenever you ...
- **Stonecunning** (*Dwarf*) — As a Bonus Action, you gain Tremorsense with a range of 60 feet for 10 minutes. ...
- **Origin Feat: Savage Attacker** (*Soldier*) — Origin Feat
Once per turn on a weapon hit, roll the weapon's damage dice twice a...
- **Fighting Style** (*Fighter 1*) — Gain a Fighting Style feat of your choice (Defense recommended); replaceable wit...
- **Second Wind** [2/2, 1 back on short rest, all on long rest] (*Fighter 1*) — As a Bonus Action, regain 1d10 + your Fighter level HP. 2 uses (regain one on Sh...
- **Weapon Mastery** (*Fighter 1*) — Use the mastery property of three kinds of Simple or Martial weapons of your cho...
- **Fighting Style: Defense** (*Fighter*) — +1 AC while wearing armor (counted in his AC of 17).
- **Mastery: Greatsword (Graze)** (*Fighter*) — On a miss, deal Strength modifier (3) slashing damage anyway.
- **Mastery: Flail (Sap)** (*Fighter*) — A target hit has Disadvantage on its next attack roll before your next turn.
- **Mastery: Javelin (Slow)** (*Fighter*) — A target hit and damaged has its Speed reduced by 10 feet until your next turn.

## Description

Grey-bearded, broad, unhurried. Keeps his boots better than his temper.

## Bio

Twenty years a soldier, home for the salt season to see his sister Orla. He arrived two days after she walked into the harbour in her nightshirt, awake as you please, according to the one person who saw.

---
*Generated by dm20-protocol — edit YAML frontmatter above to propose changes.*
