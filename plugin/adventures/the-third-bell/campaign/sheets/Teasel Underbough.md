---
# System
dm20_id: jvUtwcpi
dm20_version: 26
dm20_last_sync: "2026-12-29T22:51:48"

# Identity
name: Teasel Underbough
player: null
class: Rogue
level: 1
subclass: null
race: Halfling
subrace: null
background: Criminal
alignment: null
experience_points: 0

# Abilities
strength: 8
dexterity: 17
constitution: 14
intelligence: 14
wisdom: 12
charisma: 10

# Combat
armor_class: 14
hit_points_max: 10
hit_points_current: 10
temporary_hit_points: 0
speed: 30
hit_dice_type: d8
hit_dice_remaining: 1d8
inspiration: false

# Proficiencies
skill_proficiencies: [Sleight of Hand, Stealth, Perception, Investigation, Acrobatics, Deception]
saving_throw_proficiencies: [DEX, INT]
tool_proficiencies: ["Thieves' Tools"]
languages: []

# Spellcasting
spellcasting_ability: null
spell_slots: {}
spell_slots_used: {}
spells_known: []

# Equipment
equipment:
  weapon_main:
    id: ePsJA24z
    name: Shortsword
    description: null
    quantity: 1
    weight: 2.0
    value: null
    item_type: weapon
    properties:
      damage: 1d6 piercing
      properties:
      - Finesse
      - Light
      range:
        normal: 5
      category: Martial Melee
  weapon_off: null
  armor:
    id: 8wdH4VNi
    name: Leather Armor
    description: null
    quantity: 1
    weight: 10.0
    value: null
    item_type: armor
    properties:
      armor_category: Light
      armor_class:
        base: 11
        dex_bonus: true
  shield: null
inventory:
- id: ojrwyVBK
  name: Dagger
  description: null
  quantity: 4
  weight: 1.0
  value: null
  item_type: weapon
  properties:
    damage: 1d4 piercing
    properties:
    - Finesse
    - Light
    - Thrown
    range:
      normal: 5
    category: Simple Melee
- id: QH9zWgHd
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
- id: LsWnq2ZU
  name: Arrows
  description: null
  quantity: 20
  weight: 1.0
  value: null
  item_type: ammunition
  properties: {}
- id: wTsGCmEj
  name: Quiver
  description: null
  quantity: 1
  weight: 1.0
  value: null
  item_type: misc
  properties: {}
- id: qDAjhBPt
  name: Thieves' Tools
  description: null
  quantity: 2
  weight: 1.0
  value: null
  item_type: tool
  properties: {}
- id: K25fRHZ3
  name: Burglar's Pack
  description: null
  quantity: 1
  weight: 20.0
  value: null
  item_type: misc
  properties: {}
- id: YFkb8ExV
  name: Crowbar
  description: null
  quantity: 1
  weight: 5.0
  value: null
  item_type: misc
  properties: {}
- id: zSN4eP5V
  name: Pouch
  description: null
  quantity: 2
  weight: 1.0
  value: null
  item_type: misc
  properties: {}
- id: kwUBDdCX
  name: Traveler's Clothes
  description: null
  quantity: 1
  weight: 4.0
  value: null
  item_type: misc
  properties: {}
- id: cegMqk7Y
  name: Gold Pieces
  description: null
  quantity: 24
  weight: null
  value: 1 gp
  item_type: currency
  properties: {}

# Features
features_and_traits:
- Brave
- Halfling Nimbleness
- Luck
- Naturally Stealthy
- 'Origin Feat: Alert'
- Expertise
- Sneak Attack
- Thieves' Cant
- Weapon Mastery
features:
- name: Brave
  source: Halfling
  description: You have Advantage on saving throws you make to avoid or end the Frightened
    condition.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Halfling Nimbleness
  source: Halfling
  description: You can move through the space of any creature that is a size larger
    than you, but you can't stop in the same space.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Luck
  source: Halfling
  description: When you roll a 1 on the d20 of a D20 Test, you can reroll the die,
    and you must use the new roll.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Naturally Stealthy
  source: Halfling
  description: You can take the Hide action even when you are obscured only by a creature
    that is at least one size larger than you.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Origin Feat: Alert'
  source: Criminal
  description: 'Origin Feat

    Initiative Proficiency. When you roll Initiative, you can add your Proficiency
    Bonus to the roll. Initiative Swap. Immediately after you roll Initiative, you
    can swap your Initiative with the Initiative of one willing ally in the same combat.'
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Expertise
  source: Rogue 1
  description: Gain Expertise in two skill proficiencies of your choice (Sleight of
    Hand and Stealth recommended); two more at level 6.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Sneak Attack
  source: Rogue 1
  description: Once per turn, deal extra damage (per the table) to a creature you
    hit with a Finesse or Ranged weapon attack, if you have Advantage on the roll
    — or don't need Advantage if an ally without the Incapacitated condition is within
    5 ft of the target and you don't have Disadvantage. Damage type matches the weapon.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Thieves' Cant
  source: Rogue 1
  description: Know Thieves' Cant and one other language of your choice.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Weapon Mastery
  source: Rogue 1
  description: Use the mastery properties of two kinds of weapons you're proficient
    with (e.g. Daggers and Shortbows); change your choices on a Long Rest.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Expertise: Stealth and Sleight of Hand'
  source: Rogue
  description: 'Double proficiency bonus (+4): Stealth +7, Sleight of Hand +7.'
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Mastery: Shortsword (Vex)'
  source: Rogue
  description: After a hit that deals damage, Advantage on your next attack against
    that target before the end of your next turn.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Mastery: Dagger (Nick)'
  source: Rogue
  description: The extra Light-weapon attack is part of the Attack action instead
    of a Bonus Action.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null

# Conditions
conditions: []
active_effects: []

# Text
description: Small, quick, well-mended coat with too many pockets.
bio: "Teasel opens things. Her cousin Posy sells what's inside. Posy went ahead to Marrow Quay with both their shares, sixty gold, and hasn't been seen for five nights. Teasel has decided to be angry until she knows whether to be something else."
notes: ""

# Creation
creation_rolls: null
---
# Teasel Underbough

> *Level 1 Rogue Halfling*
> **Player:** N/A | **Background:** Criminal | **Alignment:** N/A

---

## Ability Scores

| STR | DEX | CON | INT | WIS | CHA |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **8** (-1) | **17** (+3) | **14** (+2) | **14** (+2) | **12** (+1) | **10** (+0) |

## Combat

| AC | HP | Temp HP | Speed | Prof. Bonus | Hit Dice | Inspiration |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 14 | 10/10 | 0 | 30 ft | +2 | 1d8 | No |

## Skills & Proficiencies

**Saving Throws:** DEX, INT

**Skills:** Acrobatics, Deception, Investigation, Perception, Sleight of Hand, Stealth

**Tools:** Thieves' Tools

## Equipment

- **Weapon Main:** Shortsword
- **Armor:** Leather Armor

### Inventory

| Item | Qty | Type | Weight | Value |
|------|:---:|------|:------:|------:|
| Dagger | 4 | weapon | 1.0 lb | — |
| Shortbow | 1 | weapon | 2.0 lb | — |
| Arrows | 20 | ammunition | 1.0 lb | — |
| Quiver | 1 | misc | 1.0 lb | — |
| Thieves' Tools | 2 | tool | 1.0 lb | — |
| Burglar's Pack | 1 | misc | 20.0 lb | — |
| Crowbar | 1 | misc | 5.0 lb | — |
| Pouch | 2 | misc | 1.0 lb | — |
| Traveler's Clothes | 1 | misc | 4.0 lb | — |
| Gold Pieces | 24 | currency | — | 1 gp |

## Features & Traits

- **Brave** (*Halfling*) — You have Advantage on saving throws you make to avoid or end the Frightened cond...
- **Halfling Nimbleness** (*Halfling*) — You can move through the space of any creature that is a size larger than you, b...
- **Luck** (*Halfling*) — When you roll a 1 on the d20 of a D20 Test, you can reroll the die, and you must...
- **Naturally Stealthy** (*Halfling*) — You can take the Hide action even when you are obscured only by a creature that ...
- **Origin Feat: Alert** (*Criminal*) — Origin Feat
Initiative Proficiency. When you roll Initiative, you can add your P...
- **Expertise** (*Rogue 1*) — Gain Expertise in two skill proficiencies of your choice (Sleight of Hand and St...
- **Sneak Attack** (*Rogue 1*) — Once per turn, deal extra damage (per the table) to a creature you hit with a Fi...
- **Thieves' Cant** (*Rogue 1*) — Know Thieves' Cant and one other language of your choice.
- **Weapon Mastery** (*Rogue 1*) — Use the mastery properties of two kinds of weapons you're proficient with (e.g. ...
- **Expertise: Stealth and Sleight of Hand** (*Rogue*) — Double proficiency bonus (+4): Stealth +7, Sleight of Hand +7.
- **Mastery: Shortsword (Vex)** (*Rogue*) — After a hit that deals damage, Advantage on your next attack against that target...
- **Mastery: Dagger (Nick)** (*Rogue*) — The extra Light-weapon attack is part of the Attack action instead of a Bonus Ac...

## Description

Small, quick, well-mended coat with too many pockets.

## Bio

Teasel opens things. Her cousin Posy sells what's inside. Posy went ahead to Marrow Quay with both their shares, sixty gold, and hasn't been seen for five nights. Teasel has decided to be angry until she knows whether to be something else.

---
*Generated by dm20-protocol — edit YAML frontmatter above to propose changes.*
