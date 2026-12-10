"""Wonder boards (A-side) for 7 Wonders base game."""

from __future__ import annotations

from typing import Any

from .cards import WOOD, STONE, ORE, CLAY, GLASS, PAPYRUS, TEXTILE, RAW, MANUF


def stage(
    cost: dict[str, int],
    *,
    vp: int = 0,
    military: int = 0,
    coins: int = 0,
    produces_or: tuple[str, ...] | None = None,
    effect: str | None = None,
) -> dict[str, Any]:
    return {
        "cost": dict(cost),
        "vp": vp,
        "military": military,
        "coins": coins,
        "produces_or": list(produces_or) if produces_or else [],
        "effect": effect,
    }


WONDERS: list[dict[str, Any]] = [
    {
        "id": "rhodes",
        "name": "Родос",
        "name_en": "The Colossus of Rhodes",
        "resource": ORE,
        "stages": [
            stage({WOOD: 2}, military=1),
            stage({CLAY: 3}, vp=3),
            stage({ORE: 4}, military=1),
        ],
    },
    {
        "id": "alexandria",
        "name": "Александрия",
        "name_en": "The Lighthouse of Alexandria",
        "resource": GLASS,
        "stages": [
            stage({STONE: 2}, produces_or=RAW),
            stage({ORE: 2}, vp=3),
            stage({GLASS: 2}, produces_or=MANUF),
        ],
    },
    {
        "id": "ephesus",
        "name": "Эфес",
        "name_en": "The Temple of Artemis in Ephesus",
        "resource": PAPYRUS,
        "stages": [
            stage({STONE: 2}, coins=4),
            stage({WOOD: 2}, vp=3),
            stage({PAPYRUS: 2}, coins=4),
        ],
    },
    {
        "id": "babylon",
        "name": "Вавилон",
        "name_en": "The Hanging Gardens of Babylon",
        "resource": CLAY,
        "stages": [
            stage({CLAY: 2}, vp=3),
            stage({WOOD: 3}, effect="science_wild"),
            stage({CLAY: 4}, vp=7),
        ],
    },
    {
        "id": "olympia",
        "name": "Олимпия",
        "name_en": "The Statue of Zeus at Olympia",
        "resource": WOOD,
        "stages": [
            stage({WOOD: 2}, vp=3),
            stage({STONE: 2}, effect="free_build_age"),
            stage({ORE: 2}, vp=7),
        ],
    },
    {
        "id": "halicarnassus",
        "name": "Галикарнас",
        "name_en": "The Mausoleum of Halicarnassus",
        "resource": TEXTILE,
        "stages": [
            stage({CLAY: 2}, vp=3),
            stage({ORE: 3}, effect="build_from_discard"),
            stage({TEXTILE: 2}, vp=7),
        ],
    },
    {
        "id": "giza",
        "name": "Гиза",
        "name_en": "The Pyramids of Giza",
        "resource": STONE,
        "stages": [
            stage({STONE: 2}, vp=3),
            stage({WOOD: 3}, vp=5),
            stage({STONE: 4}, vp=7),
        ],
    },
]

WONDER_BY_ID = {w["id"]: w for w in WONDERS}


def public_wonder(wonder: dict[str, Any], built_stages: int) -> dict[str, Any]:
    return {
        "id": wonder["id"],
        "name": wonder["name"],
        "resource": wonder["resource"],
        "stages_total": len(wonder["stages"]),
        "stages_built": built_stages,
        "stages": [
            {
                "index": i,
                "built": i < built_stages,
                "cost": st["cost"],
                "vp": st["vp"],
                "military": st["military"],
                "coins": st["coins"],
                "produces_or": st["produces_or"],
                "effect": st["effect"],
            }
            for i, st in enumerate(wonder["stages"])
        ],
    }
