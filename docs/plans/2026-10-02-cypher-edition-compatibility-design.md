# Cypher System 1e/2e Character-Sheet Compatibility and Layout Design

## Purpose

This guide compares the supplied first- and second-edition character sheets and
the matching reference documents. It is intended to guide future support for
both editions, more useful generated layouts, and a cautious first-to-second
edition conversion path. It is analysis and design only; it does not implement
PDF ingestion, conversion, or layout changes.

The comparison focuses on fields, play-facing mechanics, and their implications
for the application. Individual ability, type, descriptor, focus, and genre
catalogs are not audited one by one. The source sheets are blank templates, so
conversion guidance describes field compatibility rather than proving how a
particular character should be converted.

## Executive summary

The two sheets share a recognizable character core—identity, Might/Speed/
Intellect, Tier, Effort, XP, skills, abilities, attacks, cyphers, equipment,
background, notes, and portrait—but they do not represent every mechanic in
the same way. The most consequential differences for data and layout are:

1. The first-edition sheet tracks **Impaired/Debilitate** on a Damage Track;
   second edition records individual **Minor/Moderate/Major Wounds**. These
   states are not interchangeable.
2. Second edition adds an **Expert** skill rank to the sheet, alongside
   Trained, Specialized, and Inability. It also gives Assets a dedicated
   tracking column; an Asset is situational support, not a permanent skill
   rank.
3. The first-edition sheet uses a freeform **Type, Flavor, or Other** identity
   field and labels the character sentence as Descriptor / Type / Focus.
   Second edition labels Descriptor and Species (adjective), Type (noun), and
   Focus (verb). Preserve the original identity text instead of silently
   assigning it to a new field.
4. Second edition structures attacks with Modifier and Damage columns and
   adds explicit weapon/armor use, Resource Points, and Currency fields.
   First edition has freeform attack rows and labels Armor and Money in its
   equipment area.
5. Both source sheets use two landscape pages, but the second-edition reverse
   carries substantially more gameplay tracking and continuation content.
   Generated sheets should prioritize in-play information, flow long text,
   and keep each edition's mechanics visibly distinct rather than copying the
   blank form boxes.

The application currently accepts structured text files and generates one
compact layout. Supporting these sheets therefore calls for edition-aware
import and rendering around a data model that preserves shared values,
edition-specific state, and unresolved conversion details.

## Source scope

The comparison uses the supplied blank character-sheet PDFs and the supplied
first- and second-edition reference documents. The PDFs are treated as visual
field inventories; technical fillability differences are intentionally outside
this guide's scope.

## Sheet inventory

| Area | First edition sheet | Second edition sheet | Application implication |
|---|---|---|---|
| Page structure | Two landscape pages. The front holds identity, stats, recovery, damage track, skills, abilities, attacks, cyphers, and equipment. The back is largely three full-height areas for Background, Notes, and Portrait. | Two landscape pages. The front distributes identity, skills, status, recoveries, cyphers, attacks, armor/modifiers, and abilities across the page. The back includes continuations, Notes/Background, Portrait, Advancement, Resource Points, weapon/armor use, Currency, and Equipment. | Treat the forms as content references, not layout templates. In second edition, more gameplay tracking competes for space on the reverse. |
| Identity | Name; Descriptor; Type; Focus; plus a freeform “Type, Flavor, or Other” field. | Name; Descriptor and Species (adjective); Type (noun); Focus (verb). No equivalent labeled Flavor/Other field appears on the reviewed sheet. | Keep descriptor, species, flavor, and legacy freeform text separable. Never discard an unmapped identity value. |
| Core stats | Might, Speed, and Intellect, each with Pool and Edge. Tier, Effort, and XP are separate fields. | Same three stats with Pool and Edge; Tier, Effort, and XP remain explicit. | These are good shared data, but do not re-apply second-edition starting values to an existing first-edition character. |
| Injury and recovery | Recovery Roll field and checkboxes for 1 action, 1 hour, 10 minutes, and 10 hours; Damage Track has Impaired and Debilitated checkboxes. | Recovery area retains the four intervals and shows a 1d6 + Tier calculation and a note about a one-action recovery taken as a Last action. The injury area has three boxes each for Minor, Moderate, and Major Wounds, with effects printed beside them. | Render separate edition-specific injury panels. Keep Pool recovery distinct from injury healing. |
| Skills | Rows with Pool and T/S/I markers (Trained, Specialized, Inability). | Rows with Asset, T/S/E/I markers (Trained, Specialized, Expert, Inability), and Pool. | Store rank, inability, pool association, and any current Asset independently. An unmarked cell is not enough evidence to infer a value. |
| Attacks and armor | Attacks are freeform rows. Equipment includes labeled Armor and Money spaces. | Attacks have separate Modifier and Damage columns. The front has “Armor & Modifiers (Eased/Hindered)”; the back tracks Weapon Use and Armor Use as None/Light/Medium/Heavy. Currency has its own field. | Preserve raw attack and armor text; populate structured numbers only when present. Do not equate a numeric Armor value with training/use category. |
| Cyphers and abilities | Separate Special Abilities and Cyphers areas; the Cyphers area has a Limit field. | Separate Special Abilities and Cyphers areas with a Cypher Limit; both have explicit continuation space on the reverse. | Keep entries unbounded in the model and let the renderer flow them. Do not cap character data to the number of blank lines on a form. |
| Equipment and narrative | Equipment on the front; separate Background, Notes, and Portrait areas on the back. | Equipment on the back alongside Currency, advancement tracking, and portrait; Notes and Background share a large labeled region. | Store Background and Notes separately even when a source combines their display area. Keep currency distinct from equipment text. |
| Advancement | Tier, Effort, XP, and checkboxes for Increase Capabilities, Move Toward Perfection, Extra Effort, Skill Training, and Other. | Same core tracking and advancement categories; Skill Training wording differs, and the reverse adds Resource Points. | Preserve XP and advancement history as separate data. Resource Points are not XP or money. |

## Rules and data differences

The reference documents clarify which visual differences represent mechanics
and which are simply different ways of recording information.

| Domain | First-edition reference | Second-edition reference | Data and conversion consequence |
|---|---|---|---|
| Pools and character creation | Might, Speed, and Intellect each have a Pool and Edge. Pool values are shaped by character choices such as Type, Descriptor, and Focus. | The core-character rules describe Pools starting at 8 each, plus 6 points to allocate; each stat also has Edge. | Preserve the values actually read from a sheet. Do not rebuild an established first-edition character using the second-edition starting allocation. |
| Identity components | The sheet offers Descriptor, Type, Focus, and a freeform Flavor/Other field. | The sheet labels Descriptor and Species, Type, and Focus with grammatical hints for the character sentence. | Treat these as source-labeled text, not a guaranteed one-to-one mapping. Retain first-edition Flavor/Other text for user review. |
| Skills and Assets | The reference describes Trained and Specialized skill levels; the sheet also records Inability. Assets are a task benefit in the rules, even though this sheet has no dedicated Asset column. | The reference defines Trained, Specialized, and Expert skill levels. The sheet adds an Asset column as well as the T/S/E/I markers. | Add Expert as a supported second-edition rank. Keep inability explicit. Model Assets as contextual benefits, not permanent training or a skill rank. |
| Injury | The sheet records Damage Track states as Impaired or Debilitated. | The reference and sheet use wound counts—up to three Minor, three Moderate, and three Major Wounds—with different effects by severity. | There is no lossless automatic mapping from a Damage Track checkbox to wound counts. Require review or leave second-edition wounds unknown; never invent wound counts. |
| Recovery | The sheet tracks the recovery roll and four recovery intervals. | The sheet retains those intervals and adds an explicit Tier calculation and a Last-action recovery note. The rules separately describe recovering Pool points and healing Wounds. | Keep the recovery formula, recovery usage, and injury state as distinct fields. The displayed note is not a substitute for recording wounds. |
| Weapons and armor | The reference describes Armor as a flat reduction to incoming damage and gives light/medium/heavy weapon damage guidance. The sheet has an Armor label in the equipment area but no structured attack modifier/damage columns. | The core reference describes weapon and armor use categories and their task effects; the sheet separately tracks weapon/armor use, attack modifier/damage, and eased/hindered modifiers. | Preserve first-edition Armor and attack text. Do not infer second-edition use training from listed equipment or translate an Armor number into a use category. |
| Cyphers | The sheet provides a Cypher Limit and space for entries. | The second-edition core rules define a cypher limit and the sheet provides a dedicated Cypher Limit field and continuation space. | Preserve the recorded limit and entries as separate data. Do not infer missing entries from a limit value. |
| XP, advancement, and resources | XP and the common advancement choices are recorded. | XP and the common advancement choices remain, and the second-edition rules introduce Resource Points gained through advancement and spent on goals. | Keep XP, Resource Points, and Currency in different fields. Do not calculate Resource Points from XP or Money/Currency. |
| Narrative and inventory | Background, Notes, Equipment, Armor, and Money are labeled separately or within the equipment area. | Background/Notes share a display region; Equipment, Currency, and armor/weapon use tracking are distinct. | Normalize by meaning while retaining source labels and raw text for ambiguous values. |

The second-edition reference's core-character starting values are creation
guidance, not a conversion rule. Likewise, the existence of an Asset column in
the second-edition sheet does not mean Assets did not exist in first-edition
play: the first-edition reference describes them, but the form does not provide
a dedicated tracking column.

## Recommended application data shape

Use a shared character record for concepts common to both editions, with an
explicit edition and separate representations where the rules differ. This is
a design direction, not a required serialization format.

### Shared, edition-neutral content

- Identity text: name, descriptor, Type, Focus, optional species, optional
  flavor/other text, and original source wording.
- Might, Speed, and Intellect Pools and Edge; Tier; Effort; XP.
- Skills, special abilities, attacks, cyphers, equipment, Currency/Money,
  Background, Notes, and Portrait where present.
- Source edition, source filename/revision when known, and import confidence or
  unresolved text so uncertain extraction is visible rather than silently
  discarded.

### Edition-specific or contextual content

- First edition: Damage Track state and the original Armor value/description.
- Second edition: Minor/Moderate/Major Wound counts; Resource Points; weapon and
  armor use category; eased/hindered modifiers; Expert skill rank.
- Skill rank/inability and Asset must be separate concepts. Keep an
  unrecognized or unmarked rank unknown rather than defaulting it to
  untrained.
- Currency/Money and XP/Resource Points must remain separate. They have
  different roles and should not be merged into a generic “points” field.
- Preserve raw attack, Armor, and identity text alongside any parsed
  modifier, damage, use category, or normalized identity component.

## 1e-to-2e conversion boundaries

Conversion should be an explicit transformation with a review report, not a
rename of the input fields. The generated second-edition sheet should identify
unresolved source data and must not present guessed values as confirmed
mechanics.

| Source data | Suggested handling | Confidence / required review |
|---|---|---|
| Name, Type, Focus, descriptor text | Carry the literal values. Keep any freeform Flavor/Other text in a preserved legacy field until the player chooses where it belongs. | Direct carry for literal text; manual review for any attempt to map Flavor/Other to Species or another second-edition identity field. |
| Pools, Edge, Tier, Effort, XP | Carry the recorded values; do not recalculate from second-edition starting-character guidance. | Direct carry if legible and associated with the correct stat/field. |
| Skill name and explicit Trained, Specialized, or Inability marker | Carry the skill name and equivalent explicit state. Preserve Pool association if supplied. | Direct mapping only for explicit markers. A missing marker is unknown, not necessarily “untrained.” |
| First-edition skill to Expert | Do not assign Expert automatically; first-edition Trained/Specialized does not encode second-edition Expert. | Manual review; default to preserving the first-edition rank without upgrading it. |
| Asset | Preserve only if the source explicitly records the situational Asset and its context. Do not turn it into a permanent skill rank. | Contextual/manual; the first-edition sheet does not provide a dedicated Asset column. |
| Impaired/Debilitated Damage Track | Preserve the original state and show it as an unresolved injury conversion. Do not manufacture Minor/Moderate/Major wound counts. | Manual player/GM review required before filling second-edition Wound boxes. |
| Armor value or description | Preserve as legacy Armor data. Populate second-edition Armor Use only from explicit evidence of the character's use category/training. | Manual review; armor worn and ability to use armor are different facts. |
| Attack text | Carry the full text. Extract modifier and damage into separate second-edition columns only when the values are explicitly stated or reliably derived under verified rules. | Review derived values; keep the original text for traceability. |
| Money / Currency and equipment | Carry literal amounts and item descriptions separately. Do not reinterpret a freeform amount or price category. | Review if the second-edition campaign's currency representation differs. |
| XP and advancement selections | Carry XP and explicitly checked advancement history as their own values. | Review any advancement-dependent recalculation; do not treat XP as Resource Points. |
| Resource Points | Leave unset/unknown unless present in a second-edition source or explicitly supplied by the player/GM. | Never infer from first-edition XP, Money, or advancement checkboxes alone. |
| Abilities, cyphers, Background, Notes, Portrait | Carry text and media where available; retain section labels and ordering. | Direct carry when extracted confidently; review OCR or ambiguous section boundaries. |

## Optimized generated-layout recommendation

Use an edition-aware, content-first layout rather than reproducing the official
blank boxes. The proposed default is a readable two-page landscape sheet that
can grow when the character's text needs more room.

### Page 1: at-the-table reference

1. **Identity and character summary:** name, descriptor/species wording, Type,
   Focus, and edition-appropriate optional identity text.
2. **Core stats and condition:** Might/Speed/Intellect Pools and Edge, Tier,
   Effort, and XP. Show the correct injury model for the source/output edition:
   first-edition Damage Track or second-edition Wound boxes, never both as if
   they were equivalent.
3. **Immediate actions:** skills with readable rank/inability markers, attacks
   with modifier/damage when available, and weapon/armor use details where
   applicable.
4. **Frequently consulted resources:** recovery choices and formula; cypher
   limit and a concise list of current cyphers; commonly used abilities.

Give structured gameplay information predictable placement and sufficient
width. Use compact labels and aligned values rather than tiny text. Keep section
headings with their first content block.

### Page 2 and overflow: full reference

- Full special-ability and cypher descriptions, plus continuation markers.
- Equipment, Armor details, weapon/armor use, Currency, and Resource Points as
  appropriate to the edition.
- Advancement choices/history.
- Background, Notes, and optional Portrait.

Background and Notes should remain separate data even if a compact layout
places them together. Let long ability, cypher, and narrative text flow to
additional pages instead of shrinking all content to fit a fixed page count.
Avoid large fixed blank areas when the corresponding data is short.

### Layout alternatives and trade-offs

| Layout | Benefit | Cost / risk |
|---|---|---|
| Adaptive two-page baseline (recommended) | Keeps the most-used stats and actions visible together while preserving readable descriptions; uses overflow pages only when needed. | Page 2 content can vary by character, so continuation labels and page numbering must be clear. |
| Strict one-page compact | Easy to print and carry; suitable for brief summaries. | Long abilities, cyphers, and equipment force smaller text or omitted detail. Use only as an explicitly compact/summary option, not the complete default. |
| Fixed official-form replica | Familiar to players using that edition's paper sheet. | Preserves the original space allocation, can waste space for some characters, and couples rendering to a particular sheet revision. |

The recommended renderer should share typography and visual hierarchy while
conditionally rendering edition-specific fields. It should not combine the
Damage Track and Wound model into a single unlabeled health widget.

## Application impact and implementation sequence

The current application is a text-to-PDF pipeline: `main.py` selects `.txt`
inputs, `CharacterSheetParser` in `src/parser.py` parses a fixed set of
sections, and `CypherCharacterSheetPDF` in `src/pdf_generator.py` renders a
compact landscape, two-column layout. The parser's current shape includes a
single attributes object and lists for skills, attacks, cyphers, equipment,
abilities, advancements, Background, and Notes. That is a useful starting
point, but it does not represent all sheet-specific distinctions described
above.

Recommended phases for future implementation:

1. **Define and test the shared model.** Add source edition and distinct
   fields for wounds versus Damage Track, skill rank versus Asset, Armor/use
   categories, XP, Resource Points, and Currency. Preserve unknown and raw
   values.
2. **Add edition-aware import adapters.** Keep the current text input
   behavior; introduce PDF extraction for both editions and a reviewable
   diagnostic path for unreadable or ambiguous fields. Do not infer an
   edition-dependent value from a missing field.
3. **Build optimized edition-aware renderers.** Render shared data consistently
   and select the correct health, skill-rank, and equipment panels by edition.
   Keep the landscape/page-flow conventions, but let detail sections expand.
4. **Add conversion as a separate operation.** Produce a mapping summary of
   carried, transformed, and unresolved fields before generating a
   second-edition result. Require confirmation for injury, identity, skill
   rank, Armor/use, and Resource Point ambiguities.
5. **Verify both data and layout.** Use representative fixtures for each
   edition, with short and long descriptions, omitted optional sections,
   explicit and missing skill markers, each injury model, and overflow onto
   continuation pages. Test that raw source values survive import and
   conversion and that no section is clipped, overlapped, or silently lost.

## Sources and limits

- [First-edition character sheet PDF](<../../Cypher Rules/Cypher System Character Sheets-2019-09-10-1st Edition.pdf>)
- [Second-edition character sheet PDF](<../../Cypher Rules/Cypher Character Sheet-2026-07-06-2nd-Edition-Letter Size.pdf>)
- [First-edition reference document](<../../Cypher Rules/Cypher-System-Reference-Document-1st-Edition.md>) — character stats, skills, combat/Armor, and character advancement.
- [Second-edition reference document](<../../Cypher Rules/Cypher-Reference-Document-2nd-Edition.md>) — core character creation, Wounds, skills, Assets, weapons/armor, and Resource Points.
- [main.py](../../main.py), [parser.py](../../src/parser.py), and [pdf_generator.py](../../src/pdf_generator.py) — current application input, data, and rendering surfaces.

This guide compares the supplied sheet revisions and core character rules
relevant to data capture, conversion, and layout. It is not a complete audit of
every rule, character option, or ability in either reference document.
