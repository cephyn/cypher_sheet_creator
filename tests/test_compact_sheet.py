import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pypdfium2 import PdfDocument

import pypdfium2.raw as pdfium_raw

from src.compact_pdf_generator import (
    BAND_H, FONT_SIZES, LEFT_W, MARGIN, PAGE_H, PAGE_W, WOUND_W, CompactSheetPDF, rich_text,
)
from src.json_loader import load_character, parse_character

EXAMPLES = Path(__file__).resolve().parents[1] / "json-examples"
LONG_IDENTITY = {
    "descriptor": "Intelligent", "second_descriptor": "Charming", "species": "Half-Elf",
    "character_type": "Explorer", "focus": "Leads", "second_focus": "Solves Mysteries and Studies Ancient Lore",
}


def render(data, directory, with_generator=False):
    out = Path(directory) / "sheet.pdf"
    generator = CompactSheetPDF(data, str(out))
    generator.generate()
    # Load from bytes so Windows can delete the temp file while the document is open.
    doc = PdfDocument(out.read_bytes())
    return (doc, generator) if with_generator else doc


def header_text_right_of_left_column(page):
    left = MARGIN + LEFT_W
    return page.get_textpage().get_text_bounded(left, PAGE_H - MARGIN - BAND_H, PAGE_W, PAGE_H)


def header_paths(page):
    return [o.get_pos() for o in page.get_objects(filter=[pdfium_raw.FPDF_PAGEOBJ_PATH])
            if o.get_pos()[3] >= PAGE_H - MARGIN - BAND_H]


class CompactSheetTests(unittest.TestCase):
    def test_examples_fit_one_page(self):
        files = sorted(EXAMPLES.glob("*_character.json"))
        self.assertTrue(files, f"no *_character.json files found in {EXAMPLES}")
        for f in files:
            with TemporaryDirectory() as tmp:
                doc = render(load_character(f), tmp)
                self.assertEqual(len(doc), 1, f.name)

    def test_long_background_paragraph_does_not_force_smaller_font(self):
        data = parse_character({"name": "T", "abilities": [
            {"name": f"Ability {i}", "description": "word " * 40, "cost": "2", "pool": "Might"}
            for i in range(3)],
            "background": " ".join(f"w{i}" for i in range(600))})
        with TemporaryDirectory() as tmp:
            doc, generator = render(data, tmp, with_generator=True)
            self.assertEqual(len(doc), 1)
            self.assertEqual(generator.font_size, FONT_SIZES[0])

    def test_shrink_path_picks_smaller_font_on_one_page(self):
        data = parse_character({"name": "T", "abilities": [
            {"name": f"Ability {i}", "description": "word " * 60, "cost": "2", "pool": "Might"}
            for i in range(24)]})
        with TemporaryDirectory() as tmp:
            doc, generator = render(data, tmp, with_generator=True)
            self.assertEqual(len(doc), 1)
            self.assertLess(generator.font_size, FONT_SIZES[0])
            self.assertGreaterEqual(generator.font_size, FONT_SIZES[-1])

    def test_long_identity_stays_clear_of_pool_boxes(self):
        data = parse_character({"name": "Bartholomew Maximilian Fitzgerald-Montgomery of Westmarch Keep",
                                **LONG_IDENTITY})
        with TemporaryDirectory() as tmp:
            page = render(data, tmp)[0]
            text = header_text_right_of_left_column(page)
            for word in ("Bartholomew", "Westmarch", "Keep", "Mysteries", "Ancient", "Lore", "Intelligent"):
                self.assertNotIn(word, text)
            left_text = page.get_textpage().get_text_bounded(0, PAGE_H - MARGIN - 45, MARGIN + LEFT_W + 1, PAGE_H)
            self.assertIn("Bartholomew", left_text)
            self.assertIn("Intelligent", left_text)

    def test_wound_boxes_stay_inside_wound_area(self):
        counts = {"minor_wounds_max": 15, "moderate_wounds_max": 20, "major_wounds_max": 3}
        with TemporaryDirectory() as tmp:
            page = render(parse_character({"name": "W", "wounds": counts}), tmp)[0]
            wound_left = PAGE_W - MARGIN - WOUND_W
            for left, _, right, _ in header_paths(page):
                if left >= wound_left - 1:
                    self.assertLessEqual(right, PAGE_W - MARGIN + 0.5)

    def test_large_xp_fits_inside_its_box(self):
        with TemporaryDirectory() as tmp:
            page = render(parse_character({"name": "X", "experience_points": 12345, "effort": 10000}), tmp)[0]
            textpage = page.get_textpage()
            text = textpage.get_text_bounded()
            boxes = [b for b in header_paths(page) if b[2] - b[0] < 80 and b[3] - b[1] < 25]
            for value in ("12345", "10000"):
                idx = text.find(value)
                self.assertGreaterEqual(idx, 0, value)
                chars = [textpage.get_charbox(i) for i in range(idx, idx + len(value))]
                l, r = min(c[0] for c in chars), max(c[2] for c in chars)
                self.assertTrue(any(b[0] <= l and r <= b[2] for b in boxes), value)

    def test_page_is_landscape_and_has_name(self):
        f = EXAMPLES / "agent_jacobson_bookish_fbi_agent_who_solves_mysteries_mcg_character.json"
        with TemporaryDirectory() as tmp:
            doc = render(load_character(f), tmp)
            width, height = doc[0].get_size()
            self.assertGreater(width, height)
            text = doc[0].get_textpage().get_text_bounded()
            self.assertIn("Agent Jacobson", text)
            self.assertIn("Sleuthing", text)
            self.assertIn("Improved Dodging", text)

    def test_empty_character_renders(self):
        with TemporaryDirectory() as tmp:
            self.assertEqual(len(render(parse_character({}), tmp)), 1)

    def test_special_characters_are_escaped(self):
        data = parse_character({"name": "A & B <x>", "abilities": [
            {"name": "R&D", "description": "Deals 2 < 3 & more"}]})
        with TemporaryDirectory() as tmp:
            text = render(data, tmp)[0].get_textpage().get_text_bounded()
            self.assertIn("A & B <x>", text)
            self.assertIn("R&D", text)
            self.assertIn("2 < 3 & more", text)

    def test_font_sizes_are_descending_and_capped(self):
        self.assertEqual(list(FONT_SIZES), sorted(FONT_SIZES, reverse=True))
        self.assertLessEqual(FONT_SIZES[0], 11)

    def test_rich_text_converts_emphasis_markers(self):
        self.assertEqual(rich_text("a __player intrusion__ b"), "a <i>player intrusion</i> b")
        self.assertEqual(rich_text("a **bold** b"), "a <b>bold</b> b")
        self.assertEqual(rich_text("__a__ and __b__"), "<i>a</i> and <i>b</i>")

    def test_rich_text_leaves_unmatched_markers_and_escapes_html(self):
        for text in ("snake__case__name", "2 ** 3", "dangling __marker", "a ____ b", "x ** y ** z"):
            self.assertEqual(rich_text(text), text, text)
        self.assertEqual(rich_text("<b>__x__</b> & y"), "&lt;b&gt;<i>x</i>&lt;/b&gt; &amp; y")

    def test_emphasis_renders_without_literal_markers(self):
        data = parse_character({"name": "E", "abilities": [
            {"name": "A", "description": "Call a __player intrusion__ and **act** now"}]})
        with TemporaryDirectory() as tmp:
            text = render(data, tmp)[0].get_textpage().get_text_bounded()
            self.assertIn("player intrusion", text)
            self.assertNotIn("__", text)
            self.assertNotIn("**", text)

    def test_overflow_spills_to_second_page(self):
        data = parse_character({"name": "Big", "abilities": [
            {"name": f"Ability {i}", "description": "word " * 120, "cost": "2", "pool": "Might"}
            for i in range(40)]})
        with TemporaryDirectory() as tmp:
            self.assertGreaterEqual(len(render(data, tmp)), 2)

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
