# Compact 2nd Edition Sheet Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Render Cypher 2nd edition JSON exports as a one-page, printer-friendly, space-efficient PDF.

**Architecture:** `src/json_loader.py` normalises the JSON into dataclasses. `src/compact_pdf_generator.py` draws a canvas header band (name, tier/effort/XP, recovery, pools, wounds) and flows the rest (skills, weapons, abilities, cyphers, equipment, background, notes) through three ReportLab frames. It picks the largest font size that keeps everything on one page. `main.py` dispatches on the `.json` extension. The `.txt` flow is untouched.

**Tech Stack:** Python 3.13 (`.venv`), ReportLab 4.0.9, pypdfium2 4.30.0, `unittest` (pytest is not installed).

Design: [2026-10-08-compact-2nd-edition-sheet-design.md](./2026-10-08-compact-2nd-edition-sheet-design.md)

Run tests with: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`

---

### Task 1: JSON loader

**Files:**
- Create: `src/json_loader.py`
- Test: `tests/test_json_loader.py`

**Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from src.json_loader import load_character, parse_character

EXAMPLES = Path(__file__).resolve().parents[1] / "json-examples"
JACOBSON = EXAMPLES / "agent_jacobson_bookish_fbi_agent_who_solves_mysteries_mcg_character.json"


class JsonLoaderTests(unittest.TestCase):
    def test_all_examples_load(self):
        files = sorted(EXAMPLES.glob("*_character.json"))
        self.assertGreaterEqual(len(files), 8)
        for f in files:
            data = load_character(f)
            self.assertTrue(data.name, f.name)
            self.assertEqual(len(data.pools), 3)

    def test_jacobson_values(self):
        d = load_character(JACOBSON)
        self.assertEqual(d.name, "Agent Jacobson")
        self.assertEqual(d.identity, "Bookish FBI Agent who Solves Mysteries")
        self.assertEqual((d.tier, d.effort, d.xp), (1, 1, 0))
        self.assertEqual([(p.name, p.pool, p.edge) for p in d.pools],
                         [("Might", 8, 0), ("Speed", 10, 0), ("Intellect", 14, 0)])
        self.assertEqual(d.wounds, {"minor": 3, "moderate": 3, "major": 3})
        self.assertEqual(d.cypher_limit, 2)
        self.assertEqual(len(d.skills), 4)
        self.assertEqual(d.skills[0].level, "T")
        self.assertEqual(d.abilities[0].name, "Sleuthing")
        self.assertNotIn("Action.", d.abilities[0].text[-8:])  # short_description used
        self.assertEqual(d.weapons[0].damage, 2)
        self.assertEqual(d.cyphers[1].kind, "Manifest Cypher")
        self.assertEqual(d.equipment[0], "Appropriate clothing")
        self.assertEqual(len(d.equipment), 12)

    def test_missing_fields_tolerated(self):
        d = parse_character({})
        self.assertEqual(d.name, "")
        self.assertEqual(d.identity, "")
        self.assertEqual(d.skills, [])
        self.assertEqual(d.wounds, {"minor": 3, "moderate": 3, "major": 3})
        self.assertEqual(len(d.pools), 3)

    def test_display_names_and_second_values(self):
        d = parse_character({
            "descriptor": "Brash", "second_descriptor": "Calm",
            "character_type": "Spy", "character_type_display_name": "Agent",
            "focus": "Hunts", "second_focus": "Fights",
        })
        self.assertEqual(d.identity, "Brash and Calm Agent who Hunts and Fights")

    def test_skill_level_priority(self):
        d = parse_character({"skills": [
            {"name": "A", "trained": True, "specialized": True},
            {"name": "B", "trained": True, "expert": True},
            {"name": "C", "inability": True},
            {"name": "D"},
        ]})
        self.assertEqual([s.level for s in d.skills], ["S", "E", "I", ""])

    def test_rich_text_stripped(self):
        d = parse_character({"equipment_rich_text": "<p>Rope</p>\n<b>Torch</b>"})
        self.assertEqual(d.equipment, ["Rope", "Torch"])
```

**Step 2: Run to verify it fails**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_json_loader -v`
Expected: FAIL/ERROR with `ModuleNotFoundError: No module named 'src.json_loader'`

**Step 3: Write the implementation** (`src/json_loader.py`)

```python
"""Load Cypher 2nd edition JSON exports into a normalised structure."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

STATS = ("might", "speed", "intellect")


@dataclass
class Pool:
    name: str
    pool: int
    edge: int
    defense: str


@dataclass
class Skill:
    name: str
    level: str  # "", "T", "S", "E" or "I"
    asset: int


@dataclass
class Ability:
    name: str
    cost: str
    pool: str
    activation: str
    text: str


@dataclass
class Weapon:
    name: str
    damage: int
    distance: str
    mod: int
    description: str


@dataclass
class Cypher:
    name: str
    level: int
    kind: str
    text: str


@dataclass
class CharacterData:
    name: str
    identity: str
    tier: int
    effort: int
    xp: int
    recovery_bonus: int
    pools: List[Pool]
    wounds: Dict[str, int]
    cypher_limit: int
    skills: List[Skill] = field(default_factory=list)
    abilities: List[Ability] = field(default_factory=list)
    weapons: List[Weapon] = field(default_factory=list)
    cyphers: List[Cypher] = field(default_factory=list)
    equipment: List[str] = field(default_factory=list)
    armor: str = ""
    background: str = ""
    notes: str = ""
    money: int = 0


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _rich(value: Any) -> str:
    text = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>", "\n", _text(value))
    return re.sub(r"<[^>]+>", "", text).strip()


def _label(d: Dict[str, Any], key: str) -> str:
    return _text(d.get(f"{key}_display_name")) or _text(d.get(key))


def _identity(d: Dict[str, Any]) -> str:
    descriptors = " and ".join(x for x in (_label(d, "descriptor"), _label(d, "second_descriptor")) if x)
    who = " ".join(x for x in (descriptors, _label(d, "species"), _label(d, "character_type")) if x)
    foci = " and ".join(x for x in (_label(d, "focus"), _label(d, "second_focus")) if x)
    return f"{who} who {foci}".strip() if foci and who else (who or foci)


def _skill_level(s: Dict[str, Any]) -> str:
    for flag, mark in (("inability", "I"), ("expert", "E"), ("specialized", "S"), ("trained", "T")):
        if s.get(flag):
            return mark
    return ""


def parse_character(d: Dict[str, Any]) -> CharacterData:
    wounds = d.get("wounds") or {}
    pools = [
        Pool(
            name=stat.title(),
            pool=_int(d.get(f"{stat}_pool"), _int(d.get(stat))),
            edge=_int(d.get(f"{stat}_edge")),
            defense=_text(d.get(f"{stat}_defense")),
        )
        for stat in STATS
    ]
    return CharacterData(
        name=_text(d.get("name")),
        identity=_identity(d),
        tier=_int(d.get("tier"), 1),
        effort=_int(d.get("effort"), 1),
        xp=_int(d.get("experience_points")),
        recovery_bonus=_int(d.get("recovery_adj")),
        pools=pools,
        wounds={
            "minor": _int(wounds.get("minor_wounds_max"), 3),
            "moderate": _int(wounds.get("moderate_wounds_max"), 3),
            "major": _int(wounds.get("major_wounds_max"), 3),
        },
        cypher_limit=_int(d.get("cypher_carrying_capacity")),
        skills=[
            Skill(_text(s.get("name")), _skill_level(s), _int(s.get("asset")))
            for s in d.get("skills") or []
        ],
        abilities=[
            Ability(
                name=_text(a.get("name")),
                cost=_text(a.get("cost")),
                pool=_text(a.get("pool")),
                activation=_text(a.get("activation")),
                text=_text(a.get("short_description")) or _text(a.get("description")),
            )
            for a in d.get("abilities") or []
        ],
        weapons=[
            Weapon(
                name=_text(w.get("name")),
                damage=_int(w.get("damage")),
                distance=_text(w.get("distance")),
                mod=_int(w.get("mod")),
                description=_text(w.get("description")),
            )
            for w in d.get("weapons") or []
        ],
        cyphers=[
            Cypher(
                name=_text(c.get("name")),
                level=_int(c.get("level")),
                kind=_text(c.get("kind")) or "Cypher",
                text=_text(c.get("description")),
            )
            for c in d.get("cyphers") or []
        ],
        equipment=[ln.strip() for ln in _rich(d.get("equipment_rich_text")).splitlines() if ln.strip()],
        armor=_rich(d.get("armor_modifiers")),
        background=_rich(d.get("background")),
        notes=_rich(d.get("notes")),
        money=_int(d.get("money")),
    )


def load_character(path: Path) -> CharacterData:
    with open(path, "r", encoding="utf-8") as f:
        return parse_character(json.load(f))
```

**Step 4: Run to verify it passes**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_json_loader -v`
Expected: 6 tests PASS. If `test_jacobson_values` fails on the "Action." check, inspect `short_description` in the example JSON and fix the assertion, not the data.

**Step 5: Commit**

```bash
git add src/json_loader.py tests/test_json_loader.py
git commit -m "feat: add 2nd edition JSON loader"
```

---

### Task 2: Compact PDF generator

**Files:**
- Create: `src/compact_pdf_generator.py`
- Test: `tests/test_compact_sheet.py`

**Step 1: Write the failing test**

```python
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdfium2 import PdfDocument

from src.compact_pdf_generator import CompactSheetPDF
from src.json_loader import load_character, parse_character

EXAMPLES = Path(__file__).resolve().parents[1] / "json-examples"


def render(data, directory):
    out = Path(directory) / "sheet.pdf"
    CompactSheetPDF(data, str(out)).generate()
    return PdfDocument(str(out))


class CompactSheetTests(unittest.TestCase):
    def test_examples_fit_one_page(self):
        for f in sorted(EXAMPLES.glob("*_character.json")):
            with TemporaryDirectory() as tmp:
                doc = render(load_character(f), tmp)
                self.assertEqual(len(doc), 1, f.name)

    def test_page_is_landscape_and_has_name(self):
        f = EXAMPLES / "agent_jacobson_bookish_fbi_agent_who_solves_mysteries_mcg_character.json"
        with TemporaryDirectory() as tmp:
            doc = render(load_character(f), tmp)
            width, height = doc[0].get_size()
            self.assertGreater(width, height)
            text = doc[0].get_textpage().get_text_range()
            self.assertIn("Agent Jacobson", text)
            self.assertIn("Sleuthing", text)
            self.assertIn("Improved Dodging", text)

    def test_empty_character_renders(self):
        with TemporaryDirectory() as tmp:
            self.assertEqual(len(render(parse_character({}), tmp)), 1)

    def test_special_characters_are_escaped(self):
        data = parse_character({"name": "A & B <x>", "abilities": [
            {"name": "R&D", "description": "Deals <b>2 damage"}]})
        with TemporaryDirectory() as tmp:
            text = render(data, tmp)[0].get_textpage().get_text_range()
            self.assertIn("A & B <x>", text)

    def test_overflow_spills_to_second_page(self):
        data = parse_character({"name": "Big", "abilities": [
            {"name": f"Ability {i}", "description": "word " * 120, "cost": "2", "pool": "Might"}
            for i in range(40)]})
        with TemporaryDirectory() as tmp:
            self.assertGreaterEqual(len(render(data, tmp)), 2)
```

**Step 2: Run to verify it fails**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_compact_sheet -v`
Expected: ERROR `ModuleNotFoundError: No module named 'src.compact_pdf_generator'`

**Step 3: Write the implementation** (`src/compact_pdf_generator.py`)

```python
"""Compact, printer-friendly one-page renderer for Cypher 2nd edition characters."""

from io import BytesIO
from typing import List
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, black
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from src.json_loader import CharacterData

MAROON = HexColor("#7B2A2A")
GREY = HexColor("#777777")
PAGE_W, PAGE_H = landscape(letter)
MARGIN = 0.3 * inch
GUTTER = 0.15 * inch
BAND_H = 1.15 * inch
BAND_GAP = 9
COLS = 3
# Largest size that keeps the sheet on one page wins; 6.5 is the legibility floor.
FONT_SIZES = (9.5, 9, 8.5, 8, 7.5, 7, 6.5)


def _fit(text: str, font: str, size: float, width: float) -> float:
    while size > 6 and stringWidth(text, font, size) > width:
        size -= 0.5
    return size


class CompactSheetPDF:
    def __init__(self, data: CharacterData, output_path: str):
        self.data = data
        self.output_path = output_path

    def generate(self) -> None:
        size = FONT_SIZES[-1]
        for candidate in FONT_SIZES:
            if self._build(BytesIO(), candidate) == 1:
                size = candidate
                break
        self._build(self.output_path, size)

    # ---- document -------------------------------------------------------
    def _build(self, target, size: float) -> int:
        doc = BaseDocTemplate(
            target,
            pagesize=(PAGE_W, PAGE_H),
            leftMargin=MARGIN,
            rightMargin=MARGIN,
            topMargin=MARGIN,
            bottomMargin=MARGIN,
            title=self.data.name or "Cypher Character",
        )
        col_w = (PAGE_W - 2 * MARGIN - (COLS - 1) * GUTTER) / COLS

        def frames(height: float, prefix: str) -> List[Frame]:
            return [
                Frame(
                    MARGIN + i * (col_w + GUTTER), MARGIN, col_w, height,
                    leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                    id=f"{prefix}{i}",
                )
                for i in range(COLS)
            ]

        first_h = PAGE_H - 2 * MARGIN - BAND_H - BAND_GAP
        doc.addPageTemplates([
            PageTemplate("first", frames=frames(first_h, "f"), onPage=self._draw_header),
            PageTemplate("later", frames=frames(PAGE_H - 2 * MARGIN, "l")),
        ])
        doc.build([NextPageTemplate("later")] + self._story(size, col_w))
        return doc.page

    # ---- flowing content ------------------------------------------------
    def _story(self, size: float, col_w: float) -> list:
        d = self.data
        body = ParagraphStyle("body", fontName="Helvetica", fontSize=size,
                              leading=size * 1.15, spaceAfter=size * 0.3)
        head = ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=size + 0.5,
                              leading=size + 2, textColor=MAROON)
        story: list = []

        def block(title: str, items: list, extra: str = "") -> None:
            if not items:
                return
            title_html = escape(title.upper())
            if extra:
                title_html += f' <font size="{size - 1}" color="#777777">{escape(extra)}</font>'
            header = Table([[Paragraph(title_html, head)]], colWidths=[col_w])
            header.setStyle(TableStyle([
                ("LINEBELOW", (0, 0), (-1, -1), 0.75, MAROON),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
            ]))
            story.append(Spacer(1, size * 0.5))
            story.append(KeepTogether([header, Spacer(1, 2), items[0]]))
            story.extend(items[1:])

        def lines(n: int) -> list:
            return [HRFlowable(width="100%", thickness=0.4, color=GREY, dash=(1, 2),
                               spaceBefore=size * 1.6, spaceAfter=0) for _ in range(n)]

        def paragraphs(text: str) -> list:
            return [Paragraph(escape(ln), body) for ln in text.splitlines() if ln.strip()]

        def para(html: str) -> Paragraph:
            return Paragraph(html, body)

        skills = []
        for s in d.skills:
            mark = f'<font color="#7B2A2A"><b>[{s.level}]</b></font> ' if s.level else ""
            asset = f" <i>(+{s.asset} asset)</i>" if s.asset else ""
            skills.append(para(f"{mark}<b>{escape(s.name)}</b>{asset}"))
        block("Skills", skills, "T trained  S specialized  E expert  I inability")

        weapons = []
        for w in d.weapons:
            meta = [f"Damage {w.damage}"]
            if w.distance:
                meta.append(w.distance)
            if w.mod:
                meta.append(f"{w.mod:+d} to attack")
            desc = f" {escape(w.description)}" if w.description else ""
            weapons.append(para(f"<b>{escape(w.name)}</b> <i>({escape(', '.join(meta))})</i>{desc}"))
        block("Attacks", weapons)

        block("Armor & Modifiers", paragraphs(d.armor))

        abilities = []
        for a in d.abilities:
            meta = []
            if a.cost and a.cost != "0":
                meta.append(f"{a.cost} {a.pool}".strip())
            if a.activation:
                meta.append(a.activation)
            meta_html = f" <i>({escape('; '.join(meta))})</i>" if meta else ""
            abilities.append(para(f"<b>{escape(a.name)}</b>{meta_html} {escape(a.text)}"))
        block("Special Abilities", abilities)

        cyphers = [
            para(f"<b>{escape(c.name)}</b> <i>(Level {c.level}, {escape(c.kind)})</i> {escape(c.text)}")
            for c in d.cyphers
        ]
        spare = min(3, max(0, d.cypher_limit - len(d.cyphers)))
        if cyphers or spare:
            block("Cyphers", cyphers + lines(spare),
                  f"{len(d.cyphers)} / {d.cypher_limit}" if d.cypher_limit else "")

        equipment = ", ".join(escape(e) for e in d.equipment)
        if d.money:
            equipment += f"{', ' if equipment else ''}Currency: {d.money}"
        block("Equipment", [para(equipment)] if equipment else [])

        block("Background", paragraphs(d.background))
        block("Notes", paragraphs(d.notes) + lines(3))
        return story

    # ---- header band (canvas) -------------------------------------------
    def _draw_header(self, c, doc) -> None:
        d = self.data
        top = PAGE_H - MARGIN
        bottom = top - BAND_H
        usable = PAGE_W - 2 * MARGIN
        left_w, wound_w, gap, pool_gap = 3.0 * inch, 2.45 * inch, 0.15 * inch, 0.08 * inch
        pool_w = (usable - left_w - wound_w - 2 * gap - 2 * pool_gap) / 3
        c.saveState()
        c.setLineWidth(0.8)

        # Identity
        size = _fit(d.name, "Helvetica-Bold", 16, left_w)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", size)
        c.drawString(MARGIN, top - 16, d.name)
        size = _fit(d.identity, "Helvetica", 8.5, left_w)
        c.setFont("Helvetica", size)
        c.drawString(MARGIN, top - 29, d.identity)

        # Tier / Effort / XP
        x, y = MARGIN, top - 56
        for label, value in (("TIER", d.tier), ("EFFORT", d.effort), ("XP", d.xp or "")):
            c.setFont("Helvetica-Bold", 7)
            c.setFillColor(MAROON)
            c.drawString(x, y + 5, label)
            x += stringWidth(label, "Helvetica-Bold", 7) + 3
            c.setStrokeColor(MAROON)
            c.rect(x, y, 24, 17)
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 11)
            c.drawCentredString(x + 12, y + 4.5, str(value))
            x += 24 + 10

        # Recovery
        x, y = MARGIN, top - 78
        bonus = d.tier + d.recovery_bonus
        label = f"RECOVERY 1d6+{bonus}"
        c.setFont("Helvetica-Bold", 7)
        c.setFillColor(MAROON)
        c.drawString(x, y, label)
        x += stringWidth(label, "Helvetica-Bold", 7) + 8
        for text in ("1 act", "10 min", "1 hr", "10 hr"):
            c.setStrokeColor(MAROON)
            c.rect(x, y - 1, 7, 7)
            c.setFillColor(GREY)
            c.setFont("Helvetica", 6)
            c.drawString(x + 9, y, text)
            x += 9 + stringWidth(text, "Helvetica", 6) + 6

        # Pools
        px = MARGIN + left_w + gap
        for i, p in enumerate(d.pools):
            bx = px + i * (pool_w + pool_gap)
            c.setStrokeColor(MAROON)
            c.setLineWidth(0.8)
            c.roundRect(bx, bottom, pool_w, BAND_H, 3)
            c.setFillColor(MAROON)
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(bx + pool_w / 2, top - 10, p.name.upper())
            if p.defense:
                c.setFillColor(GREY)
                c.setFont("Helvetica", 5.5)
                c.drawCentredString(bx + pool_w / 2, top - 17, f"Defense: {p.defense.title()}")
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 20)
            c.drawCentredString(bx + pool_w * 0.28, top - 42, str(p.pool))
            c.setFont("Helvetica-Bold", 14)
            c.drawCentredString(bx + pool_w * 0.72, top - 40, str(p.edge))
            c.setFillColor(GREY)
            c.setFont("Helvetica", 5.5)
            c.drawCentredString(bx + pool_w * 0.28, top - 50, "POOL")
            c.drawCentredString(bx + pool_w * 0.72, top - 50, "EDGE")
            c.setStrokeColor(GREY)
            c.setLineWidth(0.4)
            c.setDash(1, 2)
            c.line(bx + pool_w / 2, top - 24, bx + pool_w / 2, top - 52)
            c.setDash()
            c.setLineWidth(0.6)
            c.rect(bx + 4, bottom + 4, pool_w - 8, 18)
            c.setFont("Helvetica", 5)
            c.drawString(bx + 7, bottom + 6, "CURRENT")

        # Wounds
        wx = MARGIN + usable - wound_w
        c.setFillColor(MAROON)
        c.setFont("Helvetica-Bold", 7)
        c.drawString(wx, top - 9, "WOUNDS")
        for row, key in enumerate(("minor", "moderate", "major")):
            ry = top - 28 - row * 20
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 7)
            c.drawString(wx, ry + 2, key.upper())
            c.setStrokeColor(MAROON)
            c.setLineWidth(0.8)
            for n in range(d.wounds[key]):
                c.rect(wx + 48 + n * 13, ry, 10, 10)

        c.setStrokeColor(MAROON)
        c.setLineWidth(1)
        c.line(MARGIN, bottom - 3, PAGE_W - MARGIN, bottom - 3)
        c.restoreState()
```

**Step 4: Run to verify it passes**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_compact_sheet -v`
Expected: 5 tests PASS. Likely adjustments: if the text-extraction assertions fail due to ReportLab font encoding or whitespace, relax the assertion to a word substring; if `test_overflow_spills_to_second_page` stays at 1 page, raise the ability count.

**Step 5: Commit**

```bash
git add src/compact_pdf_generator.py tests/test_compact_sheet.py
git commit -m "feat: add compact one-page 2nd edition PDF generator"
```

---

### Task 3: CLI dispatch

**Files:**
- Modify: `main.py` (imports, input check, parse/generate sections)

**Step 1: Write the failing test** (append to `tests/test_compact_sheet.py`)

```python
    def test_cli_generates_pdfs_from_json(self):
        import subprocess, sys
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "main.py", "-i", str(EXAMPLES), "-p", "*_character.json", "-o", tmp],
                cwd=root, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(list(Path(tmp).glob("*.pdf"))), 8, result.stdout)
```

**Step 2: Run to verify it fails**

Run: `.\.venv\Scripts\python.exe -m unittest tests.test_compact_sheet.CompactSheetTests.test_cli_generates_pdfs_from_json -v`
Expected: FAIL (0 PDFs; the txt parser chokes on JSON, errors are printed per file).

**Step 3: Implement** in `main.py`

1. Add imports:
   ```python
   from src.json_loader import load_character
   from src.compact_pdf_generator import CompactSheetPDF
   ```
2. Add the helper above `main()`:
   ```python
   def _make_generator(source: Path, data, pdf_path: Path):
       if source.suffix.lower() == ".json":
           return CompactSheetPDF(data, str(pdf_path))
       return CypherCharacterSheetPDF(data, str(pdf_path))
   ```
3. Input check: `input_path.suffix.lower() == ".txt"` becomes `input_path.suffix.lower() in (".txt", ".json")`. Update the message to "a directory of .txt/.json files or a single file". Update the `--input`/`--pattern` help text to mention JSON, for example `-p "*.json"`.
4. Replace the read-and-parse block with:
   ```python
   if text_file.suffix.lower() == ".json":
       data = load_character(text_file)
   else:
       with open(text_file, "r", encoding="utf-8") as f:
           content = f.read()
       data = CharacterSheetParser(content).parse()
   ```
5. Replace both `CypherCharacterSheetPDF(data, str(...))` constructions with `_make_generator(text_file, data, <path>)`.

**Step 4: Run to verify it passes**

Run: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
Expected: all tests PASS, including the existing `test_cypher_layout` (txt flow unchanged).

**Step 5: Commit**

```bash
git add main.py tests/test_compact_sheet.py
git commit -m "feat(cli): generate compact sheets from 2nd edition JSON"
```

---

### Task 4: Visual verification, tuning and docs

**Files:**
- Modify: `README.md` (new "2nd Edition JSON" section), possibly constants in `src/compact_pdf_generator.py`

**Step 1:** Generate with previews:
`.\.venv\Scripts\python.exe main.py -i json-examples -p "*_character.json" -o output\json_test --debug`

**Step 2:** View `output\json_test\png_debug\<stem>\*.png` for at least Jacobson, Farrell (no weapons or cyphers) and one with many items. Check:
- Header band text doesn't overlap (name, identity, pools, wounds).
- Section headers are not stranded at column bottoms.
- The chosen font size is legible (6.5pt or larger) and the page isn't mostly blank.
- Weird characters render properly.

Fix problems by adjusting constants (BAND_H, offsets, FONT_SIZES), then rerun the tests.

**Step 3:** Add a README section: usage (`python main.py -i json-examples -p "*_character.json"`), what the sheet contains, and how description text is chosen (short text, then full-text fallback).

**Step 4:** Remove `output\json_test` and run the full test suite once more.

**Step 5: Commit**

```bash
git add README.md src/compact_pdf_generator.py
git commit -m "docs: document compact 2nd edition sheet; tune layout"
```
