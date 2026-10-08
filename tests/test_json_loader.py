import json
import tempfile
import unittest
from pathlib import Path

from src.json_loader import _rich, load_character, parse_character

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
        with open(JACOBSON, encoding="utf-8-sig") as f:
            raw = json.load(f)
        self.assertEqual(d.abilities[0].text, raw["abilities"][0]["short_description"].strip())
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

    def test_rich_preserves_comparison_prose(self):
        self.assertEqual(_rich("1 < 2 and 3 > 2"), "1 < 2 and 3 > 2")

    def test_rich_decodes_entities(self):
        self.assertEqual(_rich("<p>A &amp; B&nbsp;C</p>"), "A & B C")

    def test_rich_br_followed_by_newline_is_single_newline(self):
        self.assertEqual(_rich("a<br>\nb"), "a\nb")
        self.assertEqual(_rich("a<br/>\nb"), "a\nb")

    def test_free_text_descriptions_stripped(self):
        d = parse_character({
            "abilities": [
                {"name": "A", "short_description": "<b>Short</b> &amp; sweet"},
                {"name": "B", "description": "<p>Long</p>"},
            ],
            "cyphers": [{"name": "C", "description": "<i>Boom</i>"}],
            "weapons": [{"name": "W", "description": "<u>Sharp</u>"}],
        })
        self.assertEqual(d.abilities[0].text, "Short & sweet")
        self.assertEqual(d.abilities[1].text, "Long")
        self.assertEqual(d.cyphers[0].text, "Boom")
        self.assertEqual(d.weapons[0].description, "Sharp")

    def test_load_character_handles_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bom.json"
            p.write_bytes(b"\xef\xbb\xbf" + json.dumps({"name": "Bom"}).encode("utf-8"))
            self.assertEqual(load_character(p).name, "Bom")
