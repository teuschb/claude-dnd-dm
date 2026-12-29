---
# System
dm20_id: TKseF7as
dm20_version: 25
dm20_last_sync: "2026-12-29T22:51:48"

# Identity
name: Sister Ione Marsh
player: null
class: Cleric
level: 1
subclass: null
race: Human
subrace: null
background: Acolyte
alignment: null
experience_points: 0

# Abilities
strength: 13
dexterity: 10
constitution: 14
intelligence: 8
wisdom: 17
charisma: 13

# Combat
armor_class: 15
hit_points_max: 10
hit_points_current: 10
temporary_hit_points: 0
speed: 30
hit_dice_type: d8
hit_dice_remaining: 1d8
inspiration: false

# Proficiencies
skill_proficiencies: [Insight, Religion, Medicine, Persuasion, Perception]
saving_throw_proficiencies: [WIS, CHA]
tool_proficiencies: ["Calligrapher's Supplies"]
languages: []

# Spellcasting
spellcasting_ability: wisdom
spell_slots: {'1': 2}
spell_slots_used: {}
spells_known:
- id: QqmVUFh8
  name: Guidance
  level: 0
  school: Divination
  casting_time: Action
  range: 5
  duration: Concentration, up to 1 minute
  components:
  - V
  - S
  description: You touch a willing creature and choose a skill. Until the spell ends,
    the creature adds 1d4 to any ability check using the chosen skill.
  material_components: null
  prepared: true
- id: ikMNwPa7
  name: Sacred Flame
  level: 0
  school: Evocation
  casting_time: Action
  range: 60
  duration: Instantaneous
  components:
  - V
  - S
  description: Flame-like radiance descends on a creature that you can see within
    range. The target must succeed on a Dexterity saving throw or take 1d8 Radiant
    damage. The target gains no benefit from Half Cover or Three-Quarters Cover for
    this save.
  material_components: null
  prepared: true
- id: xbYa8dtg
  name: Thaumaturgy
  level: 0
  school: Transmutation
  casting_time: Action
  range: 30
  duration: Up to 1 minute
  components:
  - V
  description: 'You manifest a minor wonder within range. You create one of the effects
    below within range. If you cast this spell multiple times, you can have up to
    three of its 1-minute effects active at a time.

    Altered Eyes. You alter the appearance of your eyes for 1 minute.

    Booming Voice. Your voice booms up to three times as loud as normal for 1 minute.
    For the duration, you have Advantage on Charisma (Intimidation) checks.

    Fire Play. You cause flames to flicker, brighten, dim, or change color for 1 minute.

    Invisible Hand. You instantaneously cause an unlocked door or window to fly open
    or slam shut.

    Phantom Sound. You create an instantaneous sound that originates from a point
    of your choice within range, such as a rumble of thunder, the cry of a raven,
    or ominous whispers.

    Tremors. You cause harmless tremors in the ground for 1 minute.'
  material_components: null
  prepared: true
- id: qd4ki4Mp
  name: Light
  level: 0
  school: Evocation
  casting_time: Action
  range: 5
  duration: 1 hour
  components:
  - V
  - M
  description: 'You touch one Large or smaller object that isn''t being worn or carried
    by someone else. Until the spell ends, the object sheds Bright Light in a 20-foot
    radius and Dim Light for an additional 20 feet. The light can be colored as you
    like.

    Covering the object with something opaque blocks the light. The spell ends if
    you cast it again.'
  material_components: a firefly or phosphorescent moss
  prepared: true
- id: EvCAorhz
  name: Spare the Dying
  level: 0
  school: Necromancy
  casting_time: Action
  range: 15
  duration: Instantaneous
  components:
  - V
  - S
  description: Choose a creature within range that has 0 Hit Points and isn't dead.
    The creature becomes Stable.
  material_components: null
  prepared: true
- id: GyKqyosZ
  name: Mending
  level: 0
  school: Transmutation
  casting_time: 1 minute
  range: 5
  duration: Instantaneous
  components:
  - V
  - S
  - M
  description: 'This spell repairs a single break or tear in an object you touch,
    such as a broken chain link, two halves of a broken key, a torn cloak, or a leaking
    wineskin. As long as the break or tear is no larger than 1 foot in any dimension,
    you mend it, leaving no trace of the former damage.

    This spell can physically repair a magic item, but it can''t restore magic to
    such an object.'
  material_components: two lodestones
  prepared: true
- id: 5QTDrWr5
  name: Bless
  level: 1
  school: Enchantment
  casting_time: Action
  range: 30
  duration: Concentration, up to 1 minute
  components:
  - V
  - S
  - M
  description: You bless up to three creatures within range. Whenever a target makes
    an attack roll or a saving throw before the spell ends, the target adds 1d4 to
    the attack roll or save.
  material_components: a Holy Symbol, worth 5+ GP
  prepared: true
- id: XRGV3zKd
  name: Cure Wounds
  level: 1
  school: Abjuration
  casting_time: Action
  range: 5
  duration: Instantaneous
  components:
  - V
  - S
  description: A creature you touch regains a number of Hit Points equal to 2d8 plus
    your spellcasting ability modifier.
  material_components: null
  prepared: true
- id: GN29Z6g8
  name: Healing Word
  level: 1
  school: Abjuration
  casting_time: Bonus Action
  range: 60
  duration: Instantaneous
  components:
  - V
  description: A creature of your choice that you can see within range regains Hit
    Points equal to 2d4 plus your spellcasting ability modifier.
  material_components: null
  prepared: true
- id: TDA2e7SB
  name: Shield of Faith
  level: 1
  school: Abjuration
  casting_time: Bonus Action
  range: 60
  duration: Concentration, up to 10 minutes
  components:
  - V
  - S
  - M
  description: A shimmering field surrounds a creature of your choice within range,
    granting it a +2 bonus to AC for the duration.
  material_components: a prayer scroll
  prepared: true
- id: v3QB7zHK
  name: Sanctuary
  level: 1
  school: Abjuration
  casting_time: Bonus Action
  range: 30
  duration: 1 minute
  components:
  - V
  - S
  - M
  description: 'You ward a creature within range. Until the spell ends, any creature
    who targets the warded creature with an attack roll or a damaging spell must succeed
    on a Wisdom saving throw or either choose a new target or lose the attack or spell.
    This spell doesn''t protect the warded creature from areas of effect.

    The spell ends if the warded creature makes an attack roll, casts a spell, or
    deals damage.'
  material_components: a shard of glass from a mirror
  prepared: true

# Equipment
equipment:
  weapon_main:
    id: ihyEq9s4
    name: Mace
    description: null
    quantity: 1
    weight: 2.0
    value: null
    item_type: weapon
    properties:
      damage: 1d6 bludgeoning
      range:
        normal: 5
      category: Simple Melee
  weapon_off: null
  armor:
    id: jcLQMVJX
    name: Chain Shirt
    description: null
    quantity: 1
    weight: 14.0
    value: null
    item_type: armor
    properties:
      armor_category: Medium
      armor_class:
        base: 13
        dex_bonus: true
        max_bonus: 2
  shield:
    id: jNdbRE4o
    name: Shield
    description: null
    quantity: 1
    weight: 6.0
    value: null
    item_type: shield
    properties:
      armor_category: Shield
      armor_class:
        base: 2
        dex_bonus: false
inventory:
- id: Fhno3gPw
  name: Holy Symbol
  description: null
  quantity: 2
  weight: null
  value: null
  item_type: misc
  properties: {}
- id: 9BuTgpvt
  name: Priest's Pack
  description: null
  quantity: 1
  weight: 29.0
  value: null
  item_type: misc
  properties: {}
- id: 5H8BF5dX
  name: Calligrapher's Supplies
  description: null
  quantity: 1
  weight: 5.0
  value: null
  item_type: tool
  properties: {}
- id: RSbF94PV
  name: Book
  description: null
  quantity: 1
  weight: 5.0
  value: null
  item_type: misc
  properties: {}
- id: 2ZyJWsyX
  name: Parchment
  description: null
  quantity: 10
  weight: 0.0
  value: null
  item_type: misc
  properties: {}
- id: 3pDPho5t
  name: Robe
  description: null
  quantity: 1
  weight: 1.0
  value: null
  item_type: misc
  properties: {}
- id: NMx6at8R
  name: Gold Pieces
  description: null
  quantity: 15
  weight: null
  value: 1 gp
  item_type: currency
  properties: {}

# Features
features_and_traits: [Resourceful, Skillful, Versatile, "Origin Feat: Magic Initiate", Spellcasting, Divine Order]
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
- name: 'Origin Feat: Magic Initiate'
  source: Acolyte
  description: 'Origin Feat

    Two Cantrips and a level 1 spell (free-cast once per Long Rest) from the Cleric,
    Druid, or Wizard list. Repeatable, different list each time.'
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Spellcasting
  source: Cleric 1
  description: Cantrips — know 3 of your choice from the Cleric list (Guidance, Sacred
    Flame, Thaumaturgy recommended); replace one on each level-up; learn another at
    levels 4 and 10. Prepared Spells — start with 4 level-1 spells (Bless, Cure Wounds,
    Guiding Bolt, Shield of Faith recommended); the list grows per the table; can
    be freely re-chosen on a Long Rest. Wisdom is your spellcasting ability; a Holy
    Symbol works as a Spellcasting Focus.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Divine Order
  source: Cleric 1
  description: Choose one sacred role — **Protector** (proficiency with Martial weapons,
    training with Heavy armor) or **Thaumaturge** (one extra Cleric cantrip; bonus
    equal to your Wisdom modifier, minimum +1, to Intelligence (Arcana or Religion)
    checks).
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Divine Order: Thaumaturge'
  source: Cleric
  description: One extra cantrip (Light), and +2 to Arcana and Religion checks (Wisdom
    modifier, minimum 1; +3).
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: 'Origin Feat: Alert'
  source: Human (Versatile)
  description: Add Proficiency Bonus to Initiative (+2 in all); after rolling, may
    swap Initiative with a willing ally.
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null
- name: Magic Initiate (Cleric)
  source: Acolyte
  description: 'Spare the Dying and Mending, plus Sanctuary: once per Long Rest without
    a slot, or with one.'
  level_gained: 1
  uses_max: null
  uses_used: 0
  recharge: null
  short_rest_regain: null

# Conditions
conditions: []
active_effects: []

# Text
description: Thirty, sunburnt, sleeves rolled up. Laughs at the wrong moment and knows it.
bio: A foundling left on a chapel step. Father Aldous Marsh raised her and gave her his name. His last letter said there was something wrong with the new bell and that he meant to see about it. That was nine days ago.
notes: ""

# Creation
creation_rolls: null
---
# Sister Ione Marsh

> *Level 1 Cleric Human*
> **Player:** N/A | **Background:** Acolyte | **Alignment:** N/A

---

## Ability Scores

| STR | DEX | CON | INT | WIS | CHA |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **13** (+1) | **10** (+0) | **14** (+2) | **8** (-1) | **17** (+3) | **13** (+1) |

## Combat

| AC | HP | Temp HP | Speed | Prof. Bonus | Hit Dice | Inspiration |
|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 15 | 10/10 | 0 | 30 ft | +2 | 1d8 | No |

## Skills & Proficiencies

**Saving Throws:** WIS, CHA

**Skills:** Insight, Medicine, Perception, Persuasion, Religion

**Tools:** Calligrapher's Supplies

## Equipment

- **Weapon Main:** Mace
- **Armor:** Chain Shirt
- **Shield:** Shield

### Inventory

| Item | Qty | Type | Weight | Value |
|------|:---:|------|:------:|------:|
| Holy Symbol | 2 | misc | — | — |
| Priest's Pack | 1 | misc | 29.0 lb | — |
| Calligrapher's Supplies | 1 | tool | 5.0 lb | — |
| Book | 1 | misc | 5.0 lb | — |
| Parchment | 10 | misc | — | — |
| Robe | 1 | misc | 1.0 lb | — |
| Gold Pieces | 15 | currency | — | 1 gp |

## Spellcasting

**Spellcasting Ability:** Wisdom

### Spell Slots

| Lv 1 |
|:---:|
| 0/2 |

### Spells Known

| Spell | Level | School | Prepared |
|-------|:-----:|--------|:--------:|
| Guidance | Cantrip | Divination | Yes |
| Light | Cantrip | Evocation | Yes |
| Mending | Cantrip | Transmutation | Yes |
| Sacred Flame | Cantrip | Evocation | Yes |
| Spare the Dying | Cantrip | Necromancy | Yes |
| Thaumaturgy | Cantrip | Transmutation | Yes |
| Bless | 1 | Enchantment | Yes |
| Cure Wounds | 1 | Abjuration | Yes |
| Healing Word | 1 | Abjuration | Yes |
| Sanctuary | 1 | Abjuration | Yes |
| Shield of Faith | 1 | Abjuration | Yes |

## Features & Traits

- **Resourceful** (*Human*) — You gain Heroic Inspiration whenever you finish a Long Rest.
- **Skillful** (*Human*) — You gain proficiency in one skill of your choice.
- **Versatile** (*Human*) — You gain an Origin feat of your choice (see "Feats"). Skilled is recommended.
- **Origin Feat: Magic Initiate** (*Acolyte*) — Origin Feat
Two Cantrips and a level 1 spell (free-cast once per Long Rest) from...
- **Spellcasting** (*Cleric 1*) — Cantrips — know 3 of your choice from the Cleric list (Guidance, Sacred Flame, T...
- **Divine Order** (*Cleric 1*) — Choose one sacred role — **Protector** (proficiency with Martial weapons, traini...
- **Divine Order: Thaumaturge** (*Cleric*) — One extra cantrip (Light), and +2 to Arcana and Religion checks (Wisdom modifier...
- **Origin Feat: Alert** (*Human (Versatile)*) — Add Proficiency Bonus to Initiative (+2 in all); after rolling, may swap Initiat...
- **Magic Initiate (Cleric)** (*Acolyte*) — Spare the Dying and Mending, plus Sanctuary: once per Long Rest without a slot, ...

## Description

Thirty, sunburnt, sleeves rolled up. Laughs at the wrong moment and knows it.

## Bio

A foundling left on a chapel step. Father Aldous Marsh raised her and gave her his name. His last letter said there was something wrong with the new bell and that he meant to see about it. That was nine days ago.

---
*Generated by dm20-protocol — edit YAML frontmatter above to propose changes.*
