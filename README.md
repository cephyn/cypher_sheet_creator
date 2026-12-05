# Cypher Sheet Creator

A Python application that converts formatted character sheet text files into stylish, clean, and professional PDFs with an efficient modern layout.

## Features

- **Smart Parsing**: Extracts all character information from structured text files
- **Professional Layout**: Creates beautiful, multi-section character sheets
- **Modern Compact Design**: Landscape layout with tight margins, two-column flow, and minimal wasted space
- **Batch Processing**: Convert multiple character sheets at once
- **Customizable**: Easy to extend with additional styling or sections

## Project Structure

```
cypher_sheet_creator/
├── main.py              # Main entry point
├── requirements.txt     # Python dependencies
├── examples/            # Sample character sheet files
└── src/
    ├── __init__.py
    ├── parser.py        # Text file parsing logic
    └── pdf_generator.py # PDF generation and styling
```

## Installation

1. Create a virtual environment:
```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

This processes all `.txt` files in the `examples/` directory and writes PDFs to `output/`.

### Choose a different input/output

You can point the tool at any folder of `.txt` files, or a single `.txt` file, and choose a custom output directory:

```bash
# Directory of sheets
python main.py --input /path/to/my_sheets

# Single file
python main.py --input /path/to/my_sheets/character.txt

# Custom output directory
python main.py --input /path/to/my_sheets --output /path/to/exports

# Optional pattern when input is a directory
python main.py --input /path/to/my_sheets --pattern "*_final.txt"
```

### Debug mode (optional)

By default, no debug assets are produced. To create PNG previews and whitespace metrics for layout tuning, enable debug mode:

```bash
python main.py --debug
```

When debug is enabled, PNGs are written to `<output>/png_debug/` and temporary PDFs to `<output>/_debug_pdf/`.

### Layout notes

- Output is landscape Letter by default with compact margins (0.3").
- The top band includes the character name, a concise descriptor line, and a compact attributes row.
- Content flows in two columns (60/40 split) with denser spacing to reduce page count and empty areas.
- Section headers are understated; long sections wrap and split across columns/pages cleanly.

## Parsing Cypher 2nd Edition JSON files

Cypher System 2nd edition character exports (`*_character.json`) can be loaded into Python or rendered as a compact, printer-friendly PDF. Run these commands from the repository root.

### Convert JSON files to PDFs

For a directory, set a glob pattern that matches the JSON exports. The default pattern is `*.txt`, so it will not select JSON files unless you specify one:

```bash
python main.py --input json-examples --pattern "*_character.json" --output output
```

To process one JSON file, pass its path as `--input`; the file extension selects the JSON loader:

```bash
python main.py --input "json-examples/agent_jacobson_bookish_fbi_agent_who_solves_mysteries_mcg_character.json" --output output
```

`.json` files use the compact sheet renderer, while `.txt` files continue to use the text-sheet parser and renderer. Add `--debug` to generate PNG previews and whitespace metrics:

```bash
python main.py --input json-examples --pattern "*_character.json" --output output --debug
```

### Load and inspect JSON in Python

Use `load_character()` to read a JSON file and normalize it into a `CharacterData` object. To parse a JSON dictionary that is already loaded, use `parse_character()` instead:

```python
import json
from pathlib import Path

from src.json_loader import load_character, parse_character

character = load_character(Path("json-examples/agent_jacobson_bookish_fbi_agent_who_solves_mysteries_mcg_character.json"))
print(character.name)
print(character.identity)
for pool in character.pools:
    print(pool.name, pool.pool, pool.edge, pool.defense)

with Path("some_character.json").open(encoding="utf-8-sig") as file:
    raw_character = json.load(file)
character_from_dict = parse_character(raw_character)
```

The loader converts the export's JSON object into `CharacterData`; missing values use sensible empty or numeric defaults. The normalized object includes:

- `name`, `identity`, `tier`, `effort`, and `xp`
- `pools` (Might, Speed, and Intellect, each with pool, edge, and defense) and `wounds`
- `skills`, `abilities`, `weapons`, and `cyphers`
- `equipment`, `armor`, `background`, `notes`, `money`, `recovery_bonus`, and `cypher_limit`

Rich-text HTML is stripped from descriptions and free-text fields. Abilities use `short_description` when it is present, otherwise `description`; skill training is exposed as a level marker (`T`, `S`, `E`, or `I`). See [src/json_loader.py](src/json_loader.py) for the exact export-to-field mapping and [json-examples/](json-examples/) for sample files.

- **Contents**: name and identity, tier/effort/XP, recovery, Might/Speed/Intellect pools with edge and a "current" box, wound tracks, then three flowing columns: skills, attacks, armor & modifiers, special abilities, cyphers (with blank lines for unfilled slots), equipment, background and notes. Empty sections are omitted.
- **Text selection**: abilities and cyphers show `short_description` when present, otherwise `description` (HTML is stripped); attacks show their `description`. Skills show only their name and training level, with no description. `__italic__` and `**bold**` markers in the text are rendered as emphasis.
- **Auto font scaling**: the largest body size from 11pt down to 6.5pt that keeps the sheet on one page is used, so short characters get larger text.
- **Overflow**: a second page is added only if the content does not fit at 6.5pt.

## Character Sheet Format

The application expects text files with the following structure:

```
[Name] is a [Descriptor] [Type] who/with [Focus] with a [Flavor] Flavor in a [World] world

[Attributes Section]
Might:     ______ Pool: 13 Edge: 1 Defense: Practiced
...

[Special Abilities]
[Name]
    [Description]

[Skills]
[Name] ([Level])
    [Description]

[Attacks]
[Name]
    [Description]

[Cyphers]
[Name] (Level [X], [Type])
    [Description]

[Equipment]
- [Item]

[Background]
[Section]
    [Content]

[Notes]
[Section]
    [Content]
```

## Dependencies

- **reportlab**: PDF generation
- **pillow**: Image handling

## License

MIT
