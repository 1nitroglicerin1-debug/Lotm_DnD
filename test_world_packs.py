"""Тест сменных слоёв лора (world packs).

Проверки разделены на две независимые группы:

  A. БАЗОВЫЙ КОНТРАКТ ПАКА (check_contract) — обязателен для ЛЮБОГО мира.
     Загрузчик worlds.load_pack, наличие интерфейсов, структура WORLD_META,
     рабочий прокси lotm_data при WORLD_PACK=<пак>.
     Новый мир с собственной системой прогрессии должен проходить ИМЕННО это.

  B. ПАРИТЕТ LOR-СЛОЁВ (check_pack + check_math_parity) — только для
     legacy-совместимых паков LEGACY_PACKS = ("lotm", "original").
     Это не универсальное требование движка, а гарантия того, что два лор-слоя
     лежат на одной числовой математике и старые сохранения bot.db читаются 1:1.

Запуск:  python test_world_packs.py
"""
from __future__ import annotations

import importlib
import os
import sys

# Паки, обязанные сохранять числовую математику LotM (старые сохранения bot.db).
LEGACY_PACKS = ("lotm", "original")

REQUIRED_ATTRS = [
    "SEQUENCES", "TIER_OF_SEQUENCE", "SEQUENCE_OF_TIER", "SLOT_RANK_OF_TIER",
    "SLOT_COST_BY_SEQ_ACTION", "SLOT_COST_BY_SEQ_SUB", "COOLDOWN_ROUNDS_SUB",
    "SLOTS_BY_SEQUENCE", "HP_FACTOR_BY_SEQUENCE", "PROF_BY_SEQUENCE", "OPEN_TIERS",
    "FEATS_AT_SEQUENCE", "FACTIONS", "VAMPIRE_WEAKNESS", "FEATS", "PATHWAY_GROUPS",
    "GROUP_OF_PATH", "PATHWAYS", "PATHWAY_ALIASES", "FORBIDDEN_PATHWAYS",
    "SEQUENCE_TITLES", "PATHWAY_MECHANICS", "ACTING_PRINCIPLES", "BACKGROUNDS",
    "STARTING_REGIONS", "WORLD_CLOCK_EVENTS", "WORLD_META",
    "ARTIFACT_ICONS", "ARTIFACT_CURSES",
]

REQUIRED_FUNCS = [
    "sequence_table", "pathway_stat_bonus", "roll_artifact_chassis", "action_label",
    "sibling_paths", "path_name", "paths_for_faction", "get_allowed_pathways",
    "tier_data", "abilities_for_build", "hp_factor", "spell_slots_for", "max_hp_for",
    "prof_bonus", "count_skills", "pathway_mechanic_for",
]

REQUIRED_META_KEYS = [
    "key", "title_ru", "title_en", "beyonder_ru", "beyonder_en", "pathway_ru",
    "sequence_ru", "hub_ru", "spirit_world_ru", "potion_ru", "default_region",
    "gm_setting_en", "default_location_ru", "welcome_ru",
]

# Ключи, которые обязаны существовать в ОБОИХ пакетах (старые сохранения bot.db).
LEGACY_PATH_KEYS = ["fool", "door", "seer", "error", "moon", "sun", "death", "arbiter"]
LEGACY_BG_KEYS = ["detective", "noble", "scholar", "smuggler", "veteran"]
LEGACY_REGION_KEYS = ["tingen", "backlund"]

errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def check_contract(pack_key: str) -> None:
    """ГРУППА A: базовый контракт лор-слоя. Обязателен для ЛЮБОГО мира.

    Проверяет только интерфейс: движок (rules.py, combat_engine.py, хендлеры,
    web_app.py) обращается к этим именам напрямую, поэтому их обязан отдать
    каждый пак — включая будущие миры с собственной системой прогрессии.
    Числовая математика LotM здесь НЕ проверяется (см. группу B).
    """
    from worlds import load_pack

    mod, key = load_pack(pack_key)
    label = f"[{key}]"
    print(f"\n=== WORLD_PACK={key} ===")
    print(f"    мир: {mod.WORLD_META.get('title_ru')} / {mod.WORLD_META.get('title_en')}")

    # 1. Контракт атрибутов и функций
    for attr in REQUIRED_ATTRS:
        if not hasattr(mod, attr):
            fail(f"{label} отсутствует атрибут {attr}")
    for fn in REQUIRED_FUNCS:
        if not callable(getattr(mod, fn, None)):
            fail(f"{label} отсутствует функция {fn}")

    # 2. Структура WORLD_META
    if not isinstance(mod.WORLD_META, dict):
        fail(f"{label} WORLD_META не словарь")
        return
    for mk in REQUIRED_META_KEYS:
        if mk not in mod.WORLD_META:
            fail(f"{label} в WORLD_META нет ключа '{mk}'")
    if mod.WORLD_META.get("key") != key:
        fail(f"{label} WORLD_META['key']={mod.WORLD_META.get('key')}, ожидался {key}")


def check_legacy_pack(pack_key: str) -> None:
    """ГРУППА B: гарантии для legacy-паков (совместимость старых сохранений bot.db).

    Технические ключи путей/предысторий/регионов и целостность тиров 9→0.
    Будущим мирам с другой системой прогрессии эти требования НЕ предъявляются.
    """
    from worlds import load_pack

    mod, key = load_pack(pack_key)
    label = f"[{key}]"

    # 2. Технические ключи путей
    for leg in LEGACY_PATH_KEYS:
        if leg not in mod.PATHWAYS:
            fail(f"{label} нет технического ключа пути '{leg}'")
        if leg not in mod.SEQUENCE_TITLES:
            fail(f"{label} нет названий кругов для ключа '{leg}'")
        if leg not in mod.PATHWAY_MECHANICS:
            fail(f"{label} нет механики для ключа '{leg}'")
        if leg not in mod.ACTING_PRINCIPLES:
            fail(f"{label} нет заповеди Метода Отыгрыша для '{leg}'")

    # 3. Предыстории и регионы
    for bg in LEGACY_BG_KEYS:
        if bg not in mod.BACKGROUNDS:
            fail(f"{label} нет предыстории '{bg}'")
    for reg in LEGACY_REGION_KEYS:
        if reg not in mod.STARTING_REGIONS:
            fail(f"{label} нет стартового региона '{reg}'")

    # 4. Целостность тиров: 10 кругов, ветки a/b в каждом
    for path, data in mod.PATHWAYS.items():
        tiers = data.get("tiers") or {}
        if len(tiers) != 10:
            fail(f"{label} путь '{path}': тиров {len(tiers)} вместо 10")
        for seq, tier in tiers.items():
            for branch in ("core", "choice_a", "choice_b"):
                tup = tier.get(branch)
                if not tup or len(tup) != 5:
                    fail(f"{label} путь '{path}' круг {seq}: битая ветка {branch}")
            for tup in (tier["core"], tier["choice_a"], tier["choice_b"]):
                if tup[1] not in ("action", "bonus", "reaction", "passive"):
                    fail(f"{label} путь '{path}': недопустимый тип действия '{tup[1]}'")

    print(f"    путей: {len(mod.PATHWAYS)}, предысторий: {len(mod.BACKGROUNDS)}, "
          f"регионов: {len(mod.STARTING_REGIONS)}, событий часов: {len(mod.WORLD_CLOCK_EVENTS)}")
    print(f"    тиров на путь: {len(mod.PATHWAYS['fool']['tiers'])}, "
          f"умений на путь: {len(mod.abilities_for_build('fool', {str(s): 'a' for s in mod.SEQUENCES}))}")


def check_math_parity() -> None:
    """Числовая математика обоих пакетов должна совпадать 1:1."""
    from worlds import lotm_pack as A
    from worlds import original_pack as B

    print("\n=== ПАРИТЕТ МАТЕМАТИКИ lotm vs original ===")
    numeric = [
        "SEQUENCES", "TIER_OF_SEQUENCE", "SEQUENCE_OF_TIER", "SLOT_RANK_OF_TIER",
        "SLOT_COST_BY_SEQ_ACTION", "SLOT_COST_BY_SEQ_SUB", "SLOTS_BY_SEQUENCE",
        "HP_FACTOR_BY_SEQUENCE", "PROF_BY_SEQUENCE", "OPEN_TIERS", "FEATS_AT_SEQUENCE",
        "COOLDOWN_ROUNDS_SUB",
    ]
    for name in numeric:
        if getattr(A, name) != getattr(B, name):
            fail(f"паритет: {name} различается между пакетами")

    # Кости умений по кругам должны совпадать для каждого из 10 кругов.
    for seq in A.SEQUENCES:
        a_core = A.PATHWAYS["fool"]["tiers"][seq]["core"][3]
        b_core = B.PATHWAYS["fool"]["tiers"][seq]["core"][3]
        if a_core != b_core:
            fail(f"паритет: кости core на круге {seq}: {a_core} != {b_core}")

    # Производные функции от одинаковых входов должны давать одинаковый результат.
    for seq in A.SEQUENCES:
        if A.hp_factor(seq) != B.hp_factor(seq):
            fail(f"паритет: hp_factor({seq})")
        if A.prof_bonus(seq) != B.prof_bonus(seq):
            fail(f"паритет: prof_bonus({seq})")
        if A.spell_slots_for(seq) != B.spell_slots_for(seq):
            fail(f"паритет: spell_slots_for({seq})")
        if A.count_skills(seq) != B.count_skills(seq):
            fail(f"паритет: count_skills({seq})")

    # max_hp_for по каждому пути и кругу (пути сопоставляем через алиасы).
    pairs = [("fool", "seer"), ("door", "glassblower"), ("moon", "broker")]
    for a_path, b_path in pairs:
        for seq in A.SEQUENCES:
            ha = A.max_hp_for(a_path, seq, 2)
            hb = B.max_hp_for(b_path, seq, 2)
            if ha != hb:
                fail(f"паритет: max_hp_for({a_path}/{b_path}, {seq}): {ha} != {hb}")

    print(f"    сверено числовых словарей: {len(numeric)}, кругов: {len(A.SEQUENCES)}, "
          f"пар путей: {len(pairs)}")


def check_proxy(pack_name: str) -> None:
    """lotm_data должен прозрачно отдавать выбранный пакет."""
    old = os.environ.get("WORLD_PACK")
    os.environ["WORLD_PACK"] = pack_name
    for mod_name in ("lotm_data", "config"):
        sys.modules.pop(mod_name, None)
    try:
        lotm = importlib.import_module("lotm_data")
        print(f"\n=== ПРОКСИ lotm_data при WORLD_PACK={pack_name} ===")
        print(f"    WORLD_PACK={lotm.WORLD_PACK} | мир: {lotm.WORLD_META['title_ru']}")
        print(f"    PATHWAYS: {len(lotm.PATHWAYS)} | "
              f"SEQUENCE_TITLES: {len(lotm.SEQUENCE_TITLES)} | "
              f"fool 9: {lotm.SEQUENCE_TITLES['fool'][9]}")
        if lotm.WORLD_PACK != pack_name:
            fail(f"прокси: WORLD_PACK={lotm.WORLD_PACK}, ожидался {pack_name}")
        if not callable(getattr(lotm, "pathway_mechanic_for", None)):
            fail("прокси: нет pathway_mechanic_for")
        if lotm.WORLD_META.get("key") != pack_name:
            fail(f"прокси: WORLD_META['key']={lotm.WORLD_META.get('key')}, ожидался {pack_name}")
        # rules.py и combat_engine.py должны грузиться с этим пакетом.
        for engine in ("rules", "combat_engine"):
            sys.modules.pop(engine, None)
            importlib.import_module(engine)
        print("    rules.py + combat_engine.py: импорт OK")
    finally:
        if old is None:
            os.environ.pop("WORLD_PACK", None)
        else:
            os.environ["WORLD_PACK"] = old
        for mod_name in ("lotm_data", "config", "rules", "combat_engine"):
            sys.modules.pop(mod_name, None)


def main() -> int:
    print("--- ГРУППА A: базовый контракт (обязателен для всех миров) ---")
    for pack in LEGACY_PACKS:
        check_contract(pack)
    for pack in LEGACY_PACKS:
        check_proxy(pack)

    print("\n--- ГРУППА B: паритет лор-слоёв (legacy-совместимость bot.db) ---")
    for pack in LEGACY_PACKS:
        check_legacy_pack(pack)
    check_math_parity()

    print("\n" + "=" * 60)
    if errors:
        print(f"ПРОВАЛЕНО: {len(errors)} замечаний")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ: базовый контракт + паритет legacy-паков.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
