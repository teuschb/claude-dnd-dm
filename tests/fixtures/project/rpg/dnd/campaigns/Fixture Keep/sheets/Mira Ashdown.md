---
# System
dm20_id: nXAzRt4z
dm20_version: 4
dm20_last_sync: "2027-01-01T17:28:33"

# Identity
name: Mira Ashdown
player: Player One
class: Ranger
level: 1
subclass: null
race: Human
subrace: null
background: null
alignment: null
experience_points: 0

# Abilities
strength: 10
dexterity: 10
constitution: 10
intelligence: 10
wisdom: 10
charisma: 10

# Combat
armor_class: 12
hit_points_max: 10
hit_points_current: 10
temporary_hit_points: 0
speed: 30
hit_dice_type: d10
hit_dice_remaining: 1d10
inspiration: false

# Proficiencies
skill_proficiencies: [Animal Handling, Athletics, Insight]
saving_throw_proficiencies: [STR, DEX]
tool_proficiencies: []
languages: []

# Spellcasting
spellcasting_ability: wisdom
spell_slots: {'1': 2}
spell_slots_used: {}
spells_known: []

# Equipment
equipment:
  weapon_main:
    id: zK3hwFNw
    name: Longbow
    description: null
    quantity: 1
    weight: 2.0
    value: null
    item_type: weapon
    properties:
      damage: 1d8 piercing
      properties:
      - Ammunition
      - Heavy
      - Two-Handed
      range:
        normal: 150
        long: 600
      category: Martial Ranged
  weapon_off: null
  armor:
    id: X5sqd7jg
    name: Studded Leather Armor
    description: null
    quantity: 1
    weight: 13.0
    value: null
    item_type: armor
    properties:
      armor_category: Light
      armor_class:
        base: 12
        dex_bonus: true
  shield: null
inventory:
- id: ZNhekLNF
  name: Scimitar
  description: null
  quantity: 1
  weight: 3.0
  value: null
  item_type: weapon
  properties:
    damage: 1d6 slashing
    properties:
    - Finesse
    - Light
    range:
      normal: 5
    category: Martial Melee
- id: VomikkUe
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
- id: DqrwVJXy
  name: Arrows
  description: null
  quantity: 20
  weight: 1.0
  value: null
  item_type: ammunition
  properties: {}
- id: 8bA3imhn
  name: Quiver
  description: null
  quantity: 1
  weight: 1.0
  value: null
  item_type: misc
  properties: {}
- id: Y6CqUYGo
  name: Sprig of Mistletoe
  description: null
  quantity: 1
  weight: 0.0
  value: null
  item_type: misc
  properties: {}
- id: CZna7bKa
  name: Explorer's Pack
  description: null
  quantity: 1
  weight: 55.0
  value: null
  item_type: misc
  properties: {}
- id: 3J2Lj6CW
  name: Gold Pieces
  description: null
  quantity: 7
  weight: null
  value: 1 gp
  item_type: currency
  properties: {}

# Features
features_and_traits: [Resourceful, Skillful, Versatile, Favored Enemy, Spellcasting, Weapon Mastery]
features:
- name: Resourceful
  source: Human
  description: You gain Heroic Inspiration whenever you finish a Long Rest.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Skillful
  source: Human
  description: You gain proficiency in one skill of your choice.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Versatile
  source: Human
  description: You gain an Origin feat of your choice (see "Feats"). Skilled is recommended.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Favored Enemy
  source: Ranger 1
  description: "You always have the Hunter's Mark spell prepared. You can cast it\
    \ twice without expending a spell slot, and you regain all expended uses of this\
    \ ability when you finish a Long Rest.\n  The number of times you can cast the\
    \ spell without a spell slot increases when you reach certain Ranger levels, as\
    \ shown in the Favored Enemy column of the Ranger Features table."
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Spellcasting
  source: Ranger 1
  description: "You have learned to channel the magical essence of nature to cast\
    \ spells. See \"Spells\" for the rules on spellcasting. The information below\
    \ details how you use those rules with Ranger spells, which appear in the Ranger\
    \ spell list later in the class's description.\n  Spell Slots. The Ranger Features\
    \ table shows how many spell slots you have to cast your level 1+ spells. You\
    \ regain all expended slots when you finish a Long Rest.\n  Prepared Spells of\
    \ Level 1+. You prepare the list of level 1+ spells that are available for you\
    \ to cast with this feature. To start, choose two level 1\nRanger spells. Cure\
    \ Wounds and Ensnaring Strike are recommended.\n  The number of spells on your\
    \ list increases as you gain Ranger levels, as shown in the Prepared Spells column\
    \ of the Ranger Features table. Whenever that number increases, choose additional\
    \ Ranger spells until the number of spells on your list matches the number in\
    \ the Ranger Features table. The chosen spells must be of a level for which you\
    \ have spell slots. For example, if you're a level 5 Ranger, your list of prepared\
    \ spells can include six Ranger spells of level 1 or 2 in any combination.\n \
    \ If another Ranger feature gives you spells that you always have prepared, those\
    \ spells don't count against the number of spells you can prepare with this feature,\
    \ but those spells otherwise count as Ranger spells for you.\nChanging Your Prepared\
    \ Spells. Whenever you finish a Long Rest, you can replace one spell on your list\
    \ with another Ranger spell for which you have spell slots.\n  Spellcasting Ability.\
    \ Wisdom is your spellcasting ability for your Ranger spells.\n  Spellcasting\
    \ Focus. You can use a Druidic Focus as a Spellcasting Focus for your Ranger spells."
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Weapon Mastery
  source: Ranger 1
  description: "Your training with weapons allows you to use the mastery properties\
    \ of two kinds of weapons of your choice with which you have proficiency, such\
    \ as Longbows and Shortswords.\n  Whenever you finish a Long Rest, you can change\
    \ the kinds of weapons you chose. For example, you could switch to using the mastery\
    \ properties of Scimitars and Longswords."
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null

# Conditions
conditions: []
active_effects: []

# Text
description: null
bio: null
notes: ""

# Creation
creation_rolls: null
---
# Mira Ashdown

> *Level 1 Ranger Human*
> **Player:** Player One | **Background:** N/A | **Alignment:** N/A

---

## Ability Scores

| STR | DEX | CON | INT | WIS | CHA |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **10** (+0) | **10** (+0) | **10** (+0) | **10** (+0) | **10** (+0) | **10** (+0) |

## Combat

| AC | HP | Temp HP | Speed | Prof. Bonus | Hit Dice | Inspiration |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 12 | 10/10 | 0 | 30 ft | +2 | 1d10 | No |

## Skills & Proficiencies

**Saving Throws:** STR, DEX

**Skills:** Animal Handling, Athletics, Insight

## Equipment

- **Weapon Main:** Longbow
- **Armor:** Studded Leather Armor

### Inventory

| Item | Qty | Type | Weight | Value |
|------|:---:|------|:------:|------:|
| Scimitar | 1 | weapon | 3.0 lb | — |
| Shortsword | 1 | weapon | 2.0 lb | — |
| Arrows | 20 | ammunition | 1.0 lb | — |
| Quiver | 1 | misc | 1.0 lb | — |
| Sprig of Mistletoe | 1 | misc | — | — |
| Explorer's Pack | 1 | misc | 55.0 lb | — |
| Gold Pieces | 7 | currency | — | 1 gp |

## Spellcasting

**Spellcasting Ability:** Wisdom

### Spell Slots

| Lv 1 |
|:---:|
| 0/2 |

## Features & Traits

- **Resourceful** (*Human*) — You gain Heroic Inspiration whenever you finish a Long Rest.
- **Skillful** (*Human*) — You gain proficiency in one skill of your choice.
- **Versatile** (*Human*) — You gain an Origin feat of your choice (see "Feats"). Skilled is recommended.
- **Favored Enemy** (*Ranger 1*) — You always have the Hunter's Mark spell prepared. You can cast it twice without ...
- **Spellcasting** (*Ranger 1*) — You have learned to channel the magical essence of nature to cast spells. See "S...
- **Weapon Mastery** (*Ranger 1*) — Your training with weapons allows you to use the mastery properties of two kinds...

---
*Generated by dm20-protocol — edit YAML frontmatter above to propose changes.*
