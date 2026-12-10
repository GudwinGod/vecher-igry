"""
7 Wonders card catalog (base game, Russian display names).
`min_players`: card is included when table size >= this value.
"""

from __future__ import annotations

from typing import Any

# Resource keys
WOOD, STONE, ORE, CLAY = "wood", "stone", "ore", "clay"
GLASS, PAPYRUS, TEXTILE = "glass", "papyrus", "textile"
RAW = (WOOD, STONE, ORE, CLAY)
MANUF = (GLASS, PAPYRUS, TEXTILE)
ALL_RES = RAW + MANUF

SCI_COMPASS, SCI_TABLET, SCI_GEAR = "compass", "tablet", "gear"


def C(
    cid: str,
    name: str,
    age: int,
    color: str,
    *,
    min_players: int = 3,
    cost: dict[str, int] | None = None,
    coins_cost: int = 0,
    produces: dict[str, int] | None = None,
    produces_or: tuple[str, ...] | None = None,
    military: int = 0,
    vp: int = 0,
    science: str | None = None,
    coins: int = 0,
    chain_from: str | None = None,
    chain_to: str | None = None,
    effect: str | None = None,
    effect_value: int = 0,
) -> dict[str, Any]:
    return {
        "id": cid,
        "name": name,
        "age": age,
        "color": color,
        "min_players": min_players,
        "cost": dict(cost or {}),
        "coins_cost": coins_cost,
        "produces": dict(produces or {}),
        "produces_or": list(produces_or) if produces_or else [],
        "military": military,
        "vp": vp,
        "science": science,
        "coins": coins,
        "chain_from": chain_from,
        "chain_to": chain_to,
        "effect": effect,
        "effect_value": effect_value,
    }


# --- Age I ---
AGE1: list[dict[str, Any]] = [
    # Brown
    C("lumber_yard", "Лесопилка", 1, "brown", produces={WOOD: 1}),
    C("lumber_yard_4", "Лесопилка", 1, "brown", min_players=4, produces={WOOD: 1}),
    C("stone_pit", "Каменоломня", 1, "brown", produces={STONE: 1}),
    C("stone_pit_5", "Каменоломня", 1, "brown", min_players=5, produces={STONE: 1}),
    C("clay_pool", "Глиняный карьер", 1, "brown", produces={CLAY: 1}),
    C("clay_pool_5", "Глиняный карьер", 1, "brown", min_players=5, produces={CLAY: 1}),
    C("ore_vein", "Рудная жила", 1, "brown", produces={ORE: 1}),
    C("ore_vein_4", "Рудная жила", 1, "brown", min_players=4, produces={ORE: 1}),
    C("timber_yard", "Лесозаготовка", 1, "brown", coins_cost=1, produces_or=(WOOD, STONE)),
    C("clay_pit", "Глиняный карьер (смеш.)", 1, "brown", coins_cost=1, produces_or=(CLAY, ORE)),
    C("excavation", "Раскопки", 1, "brown", min_players=4, coins_cost=1, produces_or=(STONE, CLAY)),
    C("forest_cave", "Лесная пещера", 1, "brown", min_players=5, coins_cost=1, produces_or=(WOOD, ORE)),
    C("mine", "Шахта", 1, "brown", min_players=6, coins_cost=1, produces_or=(STONE, ORE)),
    C("tree_farm", "Древесная ферма", 1, "brown", min_players=6, coins_cost=1, produces_or=(WOOD, CLAY)),
    # Grey
    C("loom", "Ткацкий станок", 1, "grey", produces={TEXTILE: 1}),
    C("loom_6", "Ткацкий станок", 1, "grey", min_players=6, produces={TEXTILE: 1}),
    C("glassworks", "Стекольная мастерская", 1, "grey", produces={GLASS: 1}),
    C("glassworks_6", "Стекольная мастерская", 1, "grey", min_players=6, produces={GLASS: 1}),
    C("press", "Пресс", 1, "grey", produces={PAPYRUS: 1}),
    C("press_6", "Пресс", 1, "grey", min_players=6, produces={PAPYRUS: 1}),
    # Blue
    C("altar", "Алтарь", 1, "blue", vp=2, chain_to="temple"),
    C("altar_5", "Алтарь", 1, "blue", min_players=5, vp=2, chain_to="temple"),
    C("theater", "Театр", 1, "blue", vp=2, chain_to="statue"),
    C("theater_6", "Театр", 1, "blue", min_players=6, vp=2, chain_to="statue"),
    C("baths", "Термы", 1, "blue", cost={STONE: 1}, vp=3, chain_to="aqueduct"),
    C("baths_7", "Термы", 1, "blue", min_players=7, cost={STONE: 1}, vp=3, chain_to="aqueduct"),
    C("pawnshop", "Ломбард", 1, "blue", min_players=4, vp=3),
    C("pawnshop_7", "Ломбард", 1, "blue", min_players=7, vp=3),
    # Yellow
    C("tavern", "Таверна", 1, "yellow", min_players=4, coins=5),
    C("tavern_5", "Таверна", 1, "yellow", min_players=5, coins=5),
    C("tavern_7", "Таверна", 1, "yellow", min_players=7, coins=5),
    C("east_trading_post", "Восточный торговый пост", 1, "yellow", effect="trade_right_raw", chain_to="forum"),
    C("east_trading_post_7", "Восточный торговый пост", 1, "yellow", min_players=7, effect="trade_right_raw", chain_to="forum"),
    C("west_trading_post", "Западный торговый пост", 1, "yellow", effect="trade_left_raw", chain_to="forum"),
    C("west_trading_post_7", "Западный торговый пост", 1, "yellow", min_players=7, effect="trade_left_raw", chain_to="forum"),
    C("marketplace", "Рынок", 1, "yellow", effect="trade_manuf", chain_to="caravansery"),
    C("marketplace_6", "Рынок", 1, "yellow", min_players=6, effect="trade_manuf", chain_to="caravansery"),
    # Red
    C("stockade", "Частокол", 1, "red", cost={WOOD: 1}, military=1),
    C("stockade_7", "Частокол", 1, "red", min_players=7, cost={WOOD: 1}, military=1),
    C("barracks", "Казармы", 1, "red", cost={ORE: 1}, military=1),
    C("barracks_5", "Казармы", 1, "red", min_players=5, cost={ORE: 1}, military=1),
    C("guard_tower", "Сторожевая башня", 1, "red", cost={CLAY: 1}, military=1),
    C("guard_tower_4", "Сторожевая башня", 1, "red", min_players=4, cost={CLAY: 1}, military=1),
    # Green
    C("apothecary", "Аптека", 1, "green", cost={TEXTILE: 1}, science=SCI_COMPASS, chain_to="stables"),
    C("apothecary_5", "Аптека", 1, "green", min_players=5, cost={TEXTILE: 1}, science=SCI_COMPASS, chain_to="stables"),
    C("workshop", "Мастерская", 1, "green", cost={GLASS: 1}, science=SCI_GEAR, chain_to="archery"),
    C("workshop_7", "Мастерская", 1, "green", min_players=7, cost={GLASS: 1}, science=SCI_GEAR, chain_to="archery"),
    C("scriptorium", "Скрипторий", 1, "green", cost={PAPYRUS: 1}, science=SCI_TABLET, chain_to="courthouse"),
    C("scriptorium_4", "Скрипторий", 1, "green", min_players=4, cost={PAPYRUS: 1}, science=SCI_TABLET, chain_to="courthouse"),
]

# --- Age II ---
AGE2: list[dict[str, Any]] = [
    C("sawmill", "Лесопильня", 2, "brown", coins_cost=1, produces={WOOD: 2}),
    C("sawmill_4", "Лесопильня", 2, "brown", min_players=4, coins_cost=1, produces={WOOD: 2}),
    C("quarry", "Каменоломня II", 2, "brown", coins_cost=1, produces={STONE: 2}),
    C("quarry_4", "Каменоломня II", 2, "brown", min_players=4, coins_cost=1, produces={STONE: 2}),
    C("brickyard", "Кирпичный завод", 2, "brown", coins_cost=1, produces={CLAY: 2}),
    C("brickyard_4", "Кирпичный завод", 2, "brown", min_players=4, coins_cost=1, produces={CLAY: 2}),
    C("foundry", "Литейная", 2, "brown", coins_cost=1, produces={ORE: 2}),
    C("foundry_4", "Литейная", 2, "brown", min_players=4, coins_cost=1, produces={ORE: 2}),
    C("loom2", "Ткацкий станок II", 2, "grey", produces={TEXTILE: 1}),
    C("loom2_5", "Ткацкий станок II", 2, "grey", min_players=5, produces={TEXTILE: 1}),
    C("glassworks2", "Стекольная II", 2, "grey", produces={GLASS: 1}),
    C("glassworks2_5", "Стекольная II", 2, "grey", min_players=5, produces={GLASS: 1}),
    C("press2", "Пресс II", 2, "grey", produces={PAPYRUS: 1}),
    C("press2_5", "Пресс II", 2, "grey", min_players=5, produces={PAPYRUS: 1}),
    C("aqueduct", "Акведук", 2, "blue", cost={STONE: 3}, vp=5, chain_from="baths"),
    C("aqueduct_7", "Акведук", 2, "blue", min_players=7, cost={STONE: 3}, vp=5, chain_from="baths"),
    C("temple", "Храм", 2, "blue", cost={WOOD: 1, CLAY: 1, GLASS: 1}, vp=3, chain_from="altar", chain_to="pantheon"),
    C("temple_6", "Храм", 2, "blue", min_players=6, cost={WOOD: 1, CLAY: 1, GLASS: 1}, vp=3, chain_from="altar", chain_to="pantheon"),
    C("statue", "Статуя", 2, "blue", cost={ORE: 2, WOOD: 1}, vp=4, chain_from="theater", chain_to="gardens"),
    C("statue_7", "Статуя", 2, "blue", min_players=7, cost={ORE: 2, WOOD: 1}, vp=4, chain_from="theater", chain_to="gardens"),
    C("courthouse", "Суд", 2, "blue", cost={CLAY: 2, TEXTILE: 1}, vp=4, chain_from="scriptorium"),
    C("courthouse_5", "Суд", 2, "blue", min_players=5, cost={CLAY: 2, TEXTILE: 1}, vp=4, chain_from="scriptorium"),
    C("forum", "Форум", 2, "yellow", cost={CLAY: 2}, produces_or=MANUF, chain_from="east_trading_post", effect="from_west_or_east"),
    C("forum_6", "Форум", 2, "yellow", min_players=6, cost={CLAY: 2}, produces_or=MANUF, chain_from="east_trading_post"),
    C("forum_7", "Форум", 2, "yellow", min_players=7, cost={CLAY: 2}, produces_or=MANUF, chain_from="east_trading_post"),
    C("caravansery", "Караван-сарай", 2, "yellow", cost={WOOD: 2}, produces_or=RAW, chain_from="marketplace"),
    C("caravansery_5", "Караван-сарай", 2, "yellow", min_players=5, cost={WOOD: 2}, produces_or=RAW, chain_from="marketplace"),
    C("caravansery_6", "Караван-сарай", 2, "yellow", min_players=6, cost={WOOD: 2}, produces_or=RAW, chain_from="marketplace"),
    C("vineyard", "Виноградник", 2, "yellow", effect="coins_brown_neighbors", effect_value=1),
    C("vineyard_6", "Виноградник", 2, "yellow", min_players=6, effect="coins_brown_neighbors", effect_value=1),
    C("bazar", "Базар", 2, "yellow", min_players=4, effect="coins_grey_neighbors", effect_value=2),
    C("bazar_7", "Базар", 2, "yellow", min_players=7, effect="coins_grey_neighbors", effect_value=2),
    C("walls", "Стены", 2, "red", cost={STONE: 3}, military=2),
    C("walls_7", "Стены", 2, "red", min_players=7, cost={STONE: 3}, military=2),
    C("training_ground", "Учебный плац", 2, "red", min_players=4, cost={ORE: 2, WOOD: 1}, military=2, chain_to="circus"),
    C("training_ground_6", "Учебный плац", 2, "red", min_players=6, cost={ORE: 2, WOOD: 1}, military=2, chain_to="circus"),
    C("training_ground_7", "Учебный плац", 2, "red", min_players=7, cost={ORE: 2, WOOD: 1}, military=2, chain_to="circus"),
    C("stables", "Конюшни", 2, "red", cost={ORE: 1, CLAY: 1, WOOD: 1}, military=2, chain_from="apothecary"),
    C("stables_5", "Конюшни", 2, "red", min_players=5, cost={ORE: 1, CLAY: 1, WOOD: 1}, military=2, chain_from="apothecary"),
    C("archery_range", "Стрельбище", 2, "red", cost={WOOD: 2, ORE: 1}, military=2, chain_from="workshop"),
    C("archery_range_6", "Стрельбище", 2, "red", min_players=6, cost={WOOD: 2, ORE: 1}, military=2, chain_from="workshop"),
    C("dispensary", "Диспансер", 2, "green", cost={ORE: 2, GLASS: 1}, science=SCI_COMPASS, chain_from="apothecary", chain_to="lodge"),
    C("dispensary_4", "Диспансер", 2, "green", min_players=4, cost={ORE: 2, GLASS: 1}, science=SCI_COMPASS, chain_from="apothecary", chain_to="lodge"),
    C("laboratory", "Лаборатория", 2, "green", cost={CLAY: 2, PAPYRUS: 1}, science=SCI_GEAR, chain_from="workshop", chain_to="observatory"),
    C("laboratory_5", "Лаборатория", 2, "green", min_players=5, cost={CLAY: 2, PAPYRUS: 1}, science=SCI_GEAR, chain_from="workshop", chain_to="observatory"),
    C("library", "Библиотека", 2, "green", cost={STONE: 2, TEXTILE: 1}, science=SCI_TABLET, chain_from="scriptorium", chain_to="senate"),
    C("library_6", "Библиотека", 2, "green", min_players=6, cost={STONE: 2, TEXTILE: 1}, science=SCI_TABLET, chain_from="scriptorium", chain_to="senate"),
    C("school", "Школа", 2, "green", cost={WOOD: 1, PAPYRUS: 1}, science=SCI_TABLET, chain_to="academy"),
    C("school_7", "Школа", 2, "green", min_players=7, cost={WOOD: 1, PAPYRUS: 1}, science=SCI_TABLET, chain_to="academy"),
]

# --- Age III ---
AGE3: list[dict[str, Any]] = [
    C("pantheon", "Пантеон", 3, "blue", cost={CLAY: 2, ORE: 1, PAPYRUS: 1, TEXTILE: 1, GLASS: 1}, vp=7, chain_from="temple"),
    C("pantheon_6", "Пантеон", 3, "blue", min_players=6, cost={CLAY: 2, ORE: 1, PAPYRUS: 1, TEXTILE: 1, GLASS: 1}, vp=7, chain_from="temple"),
    C("gardens", "Сады", 3, "blue", cost={CLAY: 2, WOOD: 1}, vp=5, chain_from="statue"),
    C("gardens_4", "Сады", 3, "blue", min_players=4, cost={CLAY: 2, WOOD: 1}, vp=5, chain_from="statue"),
    C("town_hall", "Ратуша", 3, "blue", min_players=5, cost={STONE: 2, ORE: 1, GLASS: 1}, vp=6),
    C("town_hall_6", "Ратуша", 3, "blue", min_players=6, cost={STONE: 2, ORE: 1, GLASS: 1}, vp=6),
    C("town_hall_7", "Ратуша", 3, "blue", min_players=7, cost={STONE: 2, ORE: 1, GLASS: 1}, vp=6),
    C("palace", "Дворец", 3, "blue", min_players=7, cost={STONE: 1, ORE: 1, WOOD: 1, CLAY: 1, GLASS: 1, PAPYRUS: 1, TEXTILE: 1}, vp=8),
    C("palace_3", "Дворец", 3, "blue", cost={STONE: 1, ORE: 1, WOOD: 1, CLAY: 1, GLASS: 1, PAPYRUS: 1, TEXTILE: 1}, vp=8),
    C("senate", "Сенат", 3, "blue", cost={WOOD: 2, STONE: 1, ORE: 1}, vp=6, chain_from="library"),
    C("senate_5", "Сенат", 3, "blue", min_players=5, cost={WOOD: 2, STONE: 1, ORE: 1}, vp=6, chain_from="library"),
    C("haven", "Гавань", 3, "yellow", cost={WOOD: 1, ORE: 1, TEXTILE: 1}, effect="vp_coins_brown", effect_value=1, chain_from="forum"),
    C("haven_4", "Гавань", 3, "yellow", min_players=4, cost={WOOD: 1, ORE: 1, TEXTILE: 1}, effect="vp_coins_brown", effect_value=1, chain_from="forum"),
    C("lighthouse", "Маяк", 3, "yellow", cost={STONE: 1, GLASS: 1}, effect="vp_coins_yellow", effect_value=1, chain_from="caravansery"),
    C("lighthouse_6", "Маяк", 3, "yellow", min_players=6, cost={STONE: 1, GLASS: 1}, effect="vp_coins_yellow", effect_value=1, chain_from="caravansery"),
    C("chamber_of_commerce", "Торговая палата", 3, "yellow", min_players=4, cost={CLAY: 2, PAPYRUS: 1}, effect="vp_coins_grey", effect_value=2),
    C("chamber_of_commerce_6", "Торговая палата", 3, "yellow", min_players=6, cost={CLAY: 2, PAPYRUS: 1}, effect="vp_coins_grey", effect_value=2),
    C("arena", "Арена", 3, "yellow", cost={STONE: 2, ORE: 1}, effect="vp_coins_wonder", effect_value=1, chain_from="dispensary"),
    C("arena_5", "Арена", 3, "yellow", min_players=5, cost={STONE: 2, ORE: 1}, effect="vp_coins_wonder", effect_value=1, chain_from="dispensary"),
    C("arena_7", "Арена", 3, "yellow", min_players=7, cost={STONE: 2, ORE: 1}, effect="vp_coins_wonder", effect_value=1, chain_from="dispensary"),
    C("fortifications", "Укрепления", 3, "red", cost={ORE: 3, STONE: 1}, military=3, chain_from="walls"),
    C("fortifications_7", "Укрепления", 3, "red", min_players=7, cost={ORE: 3, STONE: 1}, military=3, chain_from="walls"),
    C("circus", "Цирк", 3, "red", min_players=4, cost={STONE: 3, ORE: 1}, military=3, chain_from="training_ground"),
    C("circus_5", "Цирк", 3, "red", min_players=5, cost={STONE: 3, ORE: 1}, military=3, chain_from="training_ground"),
    C("circus_6", "Цирк", 3, "red", min_players=6, cost={STONE: 3, ORE: 1}, military=3, chain_from="training_ground"),
    C("arsenal", "Арсенал", 3, "red", cost={ORE: 1, WOOD: 2, TEXTILE: 1}, military=3),
    C("arsenal_4", "Арсенал", 3, "red", min_players=4, cost={ORE: 1, WOOD: 2, TEXTILE: 1}, military=3),
    C("arsenal_7", "Арсенал", 3, "red", min_players=7, cost={ORE: 1, WOOD: 2, TEXTILE: 1}, military=3),
    C("siege_workshop", "Осадная мастерская", 3, "red", cost={WOOD: 1, CLAY: 3}, military=3, chain_from="laboratory"),
    C("siege_workshop_5", "Осадная мастерская", 3, "red", min_players=5, cost={WOOD: 1, CLAY: 3}, military=3, chain_from="laboratory"),
    C("lodge", "Ложа", 3, "green", cost={CLAY: 2, PAPYRUS: 1, TEXTILE: 1}, science=SCI_COMPASS, chain_from="dispensary"),
    C("lodge_7", "Ложа", 3, "green", min_players=7, cost={CLAY: 2, PAPYRUS: 1, TEXTILE: 1}, science=SCI_COMPASS, chain_from="dispensary"),
    C("observatory", "Обсерватория", 3, "green", cost={ORE: 2, GLASS: 1, TEXTILE: 1}, science=SCI_GEAR, chain_from="laboratory"),
    C("observatory_7", "Обсерватория", 3, "green", min_players=7, cost={ORE: 2, GLASS: 1, TEXTILE: 1}, science=SCI_GEAR, chain_from="laboratory"),
    C("university", "Университет", 3, "green", cost={WOOD: 2, PAPYRUS: 1, GLASS: 1}, science=SCI_TABLET, chain_from="library"),
    C("university_4", "Университет", 3, "green", min_players=4, cost={WOOD: 2, PAPYRUS: 1, GLASS: 1}, science=SCI_TABLET, chain_from="library"),
    C("academy", "Академия", 3, "green", cost={STONE: 3, GLASS: 1}, science=SCI_COMPASS, chain_from="school"),
    C("academy_7", "Академия", 3, "green", min_players=7, cost={STONE: 3, GLASS: 1}, science=SCI_COMPASS, chain_from="school"),
    C("study", "Кабинет", 3, "green", cost={WOOD: 1, PAPYRUS: 1, TEXTILE: 1}, science=SCI_GEAR, chain_from="school"),
    C("study_5", "Кабинет", 3, "green", min_players=5, cost={WOOD: 1, PAPYRUS: 1, TEXTILE: 1}, science=SCI_GEAR, chain_from="school"),
]

# Guilds (purple) — pick n for table size
GUILDS: list[dict[str, Any]] = [
    C("workers_guild", "Гильдия рабочих", 3, "purple", cost={ORE: 2, CLAY: 1, STONE: 1, WOOD: 1}, effect="guild_brown_neighbors"),
    C("craftsmens_guild", "Гильдия ремесленников", 3, "purple", cost={ORE: 2, STONE: 2}, effect="guild_grey_neighbors"),
    C("traders_guild", "Гильдия торговцев", 3, "purple", cost={TEXTILE: 1, PAPYRUS: 1, GLASS: 1}, effect="guild_yellow_neighbors"),
    C("philosophers_guild", "Гильдия философов", 3, "purple", cost={CLAY: 3, TEXTILE: 1, PAPYRUS: 1}, effect="guild_green_neighbors"),
    C("spies_guild", "Гильдия шпионов", 3, "purple", cost={CLAY: 3, GLASS: 1}, effect="guild_red_neighbors"),
    C("strategists_guild", "Гильдия стратегов", 3, "purple", cost={ORE: 2, STONE: 1, TEXTILE: 1}, effect="guild_defeat_neighbors"),
    C("shipowners_guild", "Гильдия судовладельцев", 3, "purple", cost={WOOD: 3, PAPYRUS: 1, GLASS: 1}, effect="guild_brown_grey_purple_self"),
    C("scientists_guild", "Гильдия учёных", 3, "purple", cost={WOOD: 2, ORE: 2, PAPYRUS: 1}, effect="guild_science_wild"),
    C("magistrates_guild", "Гильдия магистратов", 3, "purple", cost={WOOD: 3, STONE: 1, TEXTILE: 1}, effect="guild_blue_neighbors"),
    C("builders_guild", "Гильдия строителей", 3, "purple", cost={STONE: 2, CLAY: 2, GLASS: 1}, effect="guild_wonder_neighbors"),
]

CARD_BY_ID: dict[str, dict[str, Any]] = {}
for _pack in (AGE1, AGE2, AGE3, GUILDS):
    for _c in _pack:
        CARD_BY_ID[_c["id"]] = _c


def deck_for_age(age: int, n_players: int) -> list[dict[str, Any]]:
    """Build and return a shuffled-ready deck (not shuffled) for age 1–3."""
    if age == 1:
        base = [c for c in AGE1 if c["min_players"] <= n_players]
        return [dict(c) for c in base]
    if age == 2:
        base = [c for c in AGE2 if c["min_players"] <= n_players]
        return [dict(c) for c in base]
    # Age 3: structures + (n_players + 2) guilds
    base = [c for c in AGE3 if c["min_players"] <= n_players]
    guilds = [dict(c) for c in GUILDS]
    return [dict(c) for c in base] + guilds


def public_card(card: dict[str, Any] | None) -> dict[str, Any] | None:
    if not card:
        return None
    keys = (
        "id",
        "name",
        "age",
        "color",
        "cost",
        "coins_cost",
        "produces",
        "produces_or",
        "military",
        "vp",
        "science",
        "coins",
        "chain_from",
        "chain_to",
        "effect",
        "effect_value",
    )
    return {k: card.get(k) for k in keys}
