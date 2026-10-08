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
    # Load from bytes so Windows can delete the temp file while the document is open.
    return PdfDocument(out.read_bytes())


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

    def test_overflow_spills_to_second_page(self):
        data = parse_character({"name": "Big", "abilities": [
            {"name": f"Ability {i}", "description": "word " * 120, "cost": "2", "pool": "Might"}
            for i in range(40)]})
        with TemporaryDirectory() as tmp:
            self.assertGreaterEqual(len(render(data, tmp)), 2)
