"""Load Cypher 2nd edition JSON exports into a normalised structure."""

import html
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
    text = re.sub(r"(?i)<br\s*/?>(?:\r?\n)?|</p>|</div>|</li>", "\n", _text(value))
    text = re.sub(r"<[a-zA-Z/!][^>]*>", "", text)
    return html.unescape(text).replace("\u00a0", " ").strip()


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
                text=_rich(a.get("short_description")) or _rich(a.get("description")),
            )
            for a in d.get("abilities") or []
        ],
        weapons=[
            Weapon(
                name=_text(w.get("name")),
                damage=_int(w.get("damage")),
                distance=_text(w.get("distance")),
                mod=_int(w.get("mod")),
                description=_rich(w.get("description")),
            )
            for w in d.get("weapons") or []
        ],
        cyphers=[
            Cypher(
                name=_text(c.get("name")),
                level=_int(c.get("level")),
                kind=_text(c.get("kind")) or "Cypher",
                text=_rich(c.get("description")),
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
    with open(path, "r", encoding="utf-8-sig") as f:
        return parse_character(json.load(f))
