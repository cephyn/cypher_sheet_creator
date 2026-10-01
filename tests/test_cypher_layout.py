from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pypdfium2 import PdfDocument
from reportlab.platypus import FrameBreak, Spacer

from src.pdf_generator import CypherCharacterSheetPDF


class CypherLayoutTests(unittest.TestCase):
    def test_first_cypher_group_uses_first_column_after_spacer(self):
        data = {
            "header": {},
            "attributes": {},
            "special_abilities": [],
            "skills": [],
            "attacks": [],
            "cyphers": [
                {
                    "name": "Test Cypher",
                    "level": 1,
                    "type": "Subtle",
                    "description": ["A short test description."],
                }
            ],
            "equipment": [],
            "advancements": {},
            "background": {},
            "notes": {},
        }

        with TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "layout.pdf"
            generator = CypherCharacterSheetPDF(data, str(output_path))
            generator.story.extend([FrameBreak(), Spacer(1, 2)])
            generator._add_cyphers()
            generator.doc.build(generator.story)

            document = PdfDocument(str(output_path))
            try:
                self.assertEqual(len(document), 1)
                page = document[0]
                text_page = page.get_textpage()
                text = text_page.get_text_bounded()
                cyphers_index = text.index("CYPHERS")
                x0 = text_page.get_charbox(cyphers_index)[0]
                self.assertLess(x0, page.get_width() * 0.6)
            finally:
                document.close()


if __name__ == "__main__":
    unittest.main()
