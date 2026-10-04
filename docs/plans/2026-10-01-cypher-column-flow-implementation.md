# Cypher Column Flow Implementation Plan

> **For Copilot:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Prevent the first Cyphers group from skipping an available column and restore the Traveling Preacher sheet to two pages.

**Architecture:** Keep the first Cyphers section title, entry title, and description in one flat `KeepTogether`. Preserve the existing per-entry `KeepTogether` behavior for later cyphers. Add a focused PDF-layout regression test that verifies the group stays in the first body column after a spacer.

**Tech Stack:** Python, ReportLab, `unittest`, pypdfium2, Pillow.

---

### Task 1: Add a failing Cyphers frame regression test

**Files:**
- Create: `tests/test_cypher_layout.py`
- Test: `src/pdf_generator.py::_add_cyphers`

**Step 1: Write the failing test**

Create `tests/test_cypher_layout.py` with this test:

```python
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
```

The test enters the first body column, adds a spacer, and builds the first
Cyphers group. On the current implementation, the nested `KeepTogether`
advances that group into the narrower right column, so its `CYPHERS` x-position
fails the left-column threshold.

**Step 2: Run the test and confirm it fails**

Run:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_cypher_layout.py -v
```

Expected: one failure because the `CYPHERS` heading is at or beyond 60% of the
page width.

### Task 2: Flatten the first Cyphers group

**Files:**
- Modify: `src/pdf_generator.py::_add_cyphers`

**Step 1: Remove the nested wrapper**

Append the Cyphers section heading and first cypher's title and body in one
flat `KeepTogether([section_header, header_para, body_para])`. Keep every
subsequent entry in its existing `KeepTogether([header_para, body_para])`, with
the same spacer between entries. Do not change frame dimensions, general
paragraph styles, or other section rendering.

**Step 2: Run the focused test**

Run:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_cypher_layout.py -v
```

Expected: one passing test; the section starts in the left body column.

### Task 3: Verify the original sheet and repository behavior

**Files:**
- Input: `Gunsmoke Express/traveling_preacher_hardy_clever_speaker_who_rides_like_the_wind_in_a_weird_west_world.txt`
- Output: `output/traveling_preacher_hardy_clever_speaker_who_rides_like_the_wind_in_a_weird_west_world.pdf`

**Step 1: Regenerate the requested PDF with debug metrics**

Run:

```powershell
.\.venv\Scripts\python.exe main.py --input "Gunsmoke Express\traveling_preacher_hardy_clever_speaker_who_rides_like_the_wind_in_a_weird_west_world.txt" --output output --debug
```

Expected: generation succeeds, the PDF has two pages, and page two uses both
body columns rather than leaving the left column empty.

**Step 2: Run the focused test suite**

Run:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Expected: all discovered tests pass.
