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
