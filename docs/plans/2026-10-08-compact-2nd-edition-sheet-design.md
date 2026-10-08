# Compact 2nd Edition Character Sheet - Design

Date: 2026-10-08

## Goal
Render Cypher 2nd edition JSON exports (`json-examples/*.json`) as a space-efficient,
printer-friendly PDF. The official 2nd edition sheet gives fixed boxes to every
section, so sparse characters leave most of two pages empty. The compact sheet fits one
landscape Letter page and spills to a second page only when content overflows.

## Decisions
- Target: one page; second page only on overflow.
- Style: printer-friendly. Minimal fills, thin rules, maroon accents only.
- Text: use `short_description`; fall back to `description` when no short one exists.
- Approach: new JSON loader + new compact generator; existing `.txt` flow is untouched.

## Layout (landscape Letter, 0.3" margins)
- Top band (~1.1"):
  - Name, "Descriptor Type who Focus", Tier, Effort, XP, Recoveries.
  - Three Pool blocks (Might/Speed/Intellect): Pool and Edge pre-filled, a small
    "current" write-in box, defense rank.
  - One-row wound strip: minor/moderate/major boxes sized from `wounds_max`.
- Body: three flowing columns.
  - Left: skills (name, T/S/E/I marker, asset), weapons (damage, range, skill), armor.
  - Middle/right: special abilities (name, cost, pool, activation, short text),
    cyphers (level, name, text, "n / limit"), equipment as one joined paragraph,
    background, notes, currency.
- Empty sections collapse. A few write-in lines remain under Cyphers and Notes.
- Overflow: page 2 uses the same three-column flow without the header band.

## Data handling
- `*_display_name` overrides the base value when non-empty.
- `second_descriptor`, `species`, `second_focus` appear only when set.
- Skill marker from `inability`/`specialized`/`expert`/`trained` flags (highest wins).
- Names rendered as given in the JSON.
- Missing/null fields tolerated (`genre: null`, no weapons, no cyphers).

## Code
- `src/json_loader.py`: normalises JSON into a dataclass.
- `src/compact_pdf_generator.py`: ReportLab renderer.
- `main.py`: dispatches on `.json` input; debug PNG/whitespace output unchanged.

## Testing
- pytest: loader against all 8 examples plus missing/empty fields.
- pytest: generator produces a PDF and every example fits on one page.
- Visual check of rendered PNGs.
