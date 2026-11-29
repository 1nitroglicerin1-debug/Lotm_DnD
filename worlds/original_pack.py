"""WORLD PACK «original» — «Хроники Пепельного Занавеса» (Ashen Veil Chronicles).

Оригинальный авторский викторианско-оккультный сеттинг: индустриальный Вестбридж,
эликсиры Возвышения от 9-го к 0-му Кругу, Орден Серого Маятника, Твари Изнанки.

ВАЖНО (совместимость с движком и старыми сохранениями в bot.db):
    * технические ключи путей (seer, glassblower, ..., а также fool/door/detective/tingen
      и все прежние ключи предысторий и регионов) сохранены 1:1;
    * числовая математика (SEQUENCES, OPEN_TIERS, HP_FACTOR_BY_SEQUENCE, SLOTS_BY_SEQUENCE,
      PROF_BY_SEQUENCE, FEATS_AT_SEQUENCE, кости умений по тирам, ветки "a"/"b")
      полностью совпадает с пакетом lotm — rules.py и combat_engine.py работают без правок.

Формат умения: (название, действие, спасбросок|None, кубы|None, описание).
"""
from __future__ import annotations

import random

import worlds.lotm_pack as _base

# ---------------------------------------------------------------------------
# Круги Возвышения (9 -> 0). Числовой каркас копируется из эталонного пакета
# «lotm», чтобы rules.py / combat_engine.py считали одинаково в обоих мирах.
# ---------------------------------------------------------------------------

SEQUENCES = list(_base.SEQUENCES)
TIER_OF_SEQUENCE: dict[int, int] = dict(_base.TIER_OF_SEQUENCE)
SEQUENCE_OF_TIER: dict[int, int] = dict(_base.SEQUENCE_OF_TIER)
SLOT_RANK_OF_TIER: dict[int, int] = dict(_base.SLOT_RANK_OF_TIER)

SLOT_COST_BY_SEQ_ACTION: dict[int, int] = dict(_base.SLOT_COST_BY_SEQ_ACTION)
SLOT_COST_BY_SEQ_SUB: dict[int, int] = dict(_base.SLOT_COST_BY_SEQ_SUB)
COOLDOWN_ROUNDS_SUB = _base.COOLDOWN_ROUNDS_SUB

SLOTS_BY_SEQUENCE: dict[int, dict[int, int]] = _base.SLOTS_BY_SEQUENCE

HP_FACTOR_BY_SEQUENCE: dict[int, int] = _base.HP_FACTOR_BY_SEQUENCE

PROF_BY_SEQUENCE: dict[int, int] = _base.PROF_BY_SEQUENCE
OPEN_TIERS: dict[int, int] = _base.OPEN_TIERS
FEATS_AT_SEQUENCE: dict[int, int] = _base.FEATS_AT_SEQUENCE


def sequence_table() -> dict[int, dict]:
    """Прогрессия Кругов 9→0 (для справки и /abilities)."""
    return {
        s: {
            "tier": OPEN_TIERS[s],
            "prof": PROF_BY_SEQUENCE[s],
            "feats": FEATS_AT_SEQUENCE[s],
            "skills": OPEN_TIERS[s] * 2,
            "hp_mult": HP_FACTOR_BY_SEQUENCE[s],
            "slots": SLOTS_BY_SEQUENCE[s],
        }
        for s in SEQUENCES
    }


FACTIONS: dict[str, dict] = {}
VAMPIRE_WEAKNESS = ""

# ---------------------------------------------------------------------------
# Реликвии (Запечатанные Артефакты в прежней терминологии). Технические ключи
# и структура «шасси» совпадают с пакетом lotm — h_story.py и h_shop.py
# работают без правок.
# ---------------------------------------------------------------------------

ARTIFACT_ICONS = {
    "watch", "revolver", "ring", "mask", "dagger", "monocle",
    "mirror", "vial", "tome", "lantern", "cane", "tarot",
}

ARTIFACT_CURSES = [
    "Шёпот из-за Занавеса: -2% Рассудка при натуральной 1–3 на кубике",
    "Жажда эссенции: требует осторожности при длительном ношении",
    "Пепельные кошмары: после каждого боя проверка Рассудка Сл 10",
    "Голод Изнанки: притягивает внимание тварей Занавеса",
    "Эхо чужой памяти: случайные видения владельцев реликвии во сне",
    "Ржавая жадность: реликвия сопротивляется снятию при уроне",
    "Холод в костях: -1 к проверкам Выносливости на морозе",
    "Отмеченный взгляд: NPC с чутьём Изнанки замечают вашу ауру",
]

_TACTICAL_SKILLS = ["perception", "stealth", "insight", "investigation", "acrobatics", "survival"]


def roll_artifact_chassis(char: dict, quest_tier: int = 1) -> dict:
    """Сбалансированное шасси реликвии под Круг героя (Классы 3/2/1)."""
    seq = int(char.get("sequence", 9))
    if seq >= 7:
        art_class, bonus = 3, 1
    elif seq >= 5:
        art_class, bonus = 2, 2
    else:
        art_class, bonus = 1, 3

    raw_stat = PATHWAYS.get(char.get("pathway", ""), {}).get("stat", "int")
    primary = raw_stat.split("/")[0].strip() or "int"
    r = random.random()
    if r < 0.70:
        if random.random() < 0.5:
            art = {"skill": "all", "stat": primary, "bonus": bonus}
        else:
            sk = random.choice(_TACTICAL_SKILLS)
            art = {"skill": sk, "stat": "", "bonus": bonus}
    else:
        if random.random() < 0.5:
            art = {"skill": random.choice(_TACTICAL_SKILLS), "stat": "", "bonus": bonus}
        else:
            art = {"skill": "", "stat": "", "bonus": bonus, "ac_bonus": max(1, bonus - 1)}

    art["class"] = art_class
    art["icon"] = random.choice(sorted(ARTIFACT_ICONS))
    art["curse"] = random.choice(ARTIFACT_CURSES)
    art["equipped"] = False
    return art

# ---------------------------------------------------------------------------
# Лексикон генерации умений (оригинальные названия без внешних отсылок)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Лексикон генерации умений (оригинальные названия без внешних отсылок)
# ---------------------------------------------------------------------------

CIRCLE_NAMES = ["Первый", "Второй", "Третий", "Четвёртый", "Пятый",
                "Шестой", "Седьмой", "Восьмой", "Девятый", "Нулевой"]

_NOUN_CORE = ["Шёпот", "Маятник", "Печать", "Маска", "Ключ", "Разлом", "Хор", "Завеса", "Престол", "Апофеоз"]
_NOUN_A = ["Отвар", "Резонанс", "Узел", "Клинок", "Прилив", "Фиксация", "Импульс", "Виток", "Мандат", "Венец"]
_NOUN_B = ["Оберег", "Эхо", "Капкан", "Стекло", "Колокол", "Сдвиг", "Шлейф", "Петля", "Довод", "Оттиск"]

_TIER_DICE = {
    9: ("1d8", "1d6", None),
    8: ("2d8", "1d8", "2d6"),
    7: ("3d8", None, "2d8"),
    6: ("5d8", "2d8", "4d8"),
    5: ("6d8", None, "6d8"),
    4: ("8d8", "2d8", "4d8"),
    3: ("10d8", "4d8", "5d8"),
    2: ("13d8", "7d8", None),
    1: ("16d8", "8d8", "6d8"),
    0: ("22d8", "12d8", None),
}
_TIER_ACTIONS = {
    9: ("action", "bonus", "passive"),
    8: ("action", "bonus", "action"),
    7: ("action", "reaction", "action"),
    6: ("action", "bonus", "action"),
    5: ("action", "reaction", "action"),
    4: ("action", "bonus", "passive"),
    3: ("action", "bonus", "reaction"),
    2: ("action", "bonus", "passive"),
    1: ("action", "passive", "reaction"),
    0: ("action", "bonus", "passive"),
}
_RIDERS = {
    9: "цель сбита с ног",
    8: "цель ослеплена до конца раунда",
    7: "цель опутана пепельными нитями",
    6: "цель лишена реакции",
    5: "цель замедлена (нет бонусного действия)",
    4: "цель отравлена эссенцией",
    3: "цель горит (2d6 в начале хода)",
    2: "цель отмечена Печатью (помеха на спасброски)",
    1: "цель расколота (уязвимость к урону до конца раунда)",
    0: "цель оглушена и теряет концентрацию",
}

# key: (название Пути, родительный падеж для генерации названий умений).
# Числовой каркас (кость хитов, спасброски, профильные статы, кости умений по
# Кругам и обе ветки "a"/"b") берётся из шаблона базового пакета — это
# гарантирует 100% паритет математики: rules.py и combat_engine.py считают
# одинаково в обоих мирах, а старые сохранения в bot.db не ломаются.
_PATH_SPECS: dict[str, tuple[str, str]] = {
    "seer": ("Путь Провидца", "Провидца"),
    "glassblower": ("Путь Стеклодува", "Стеклодува"),
    "bellringer": ("Путь Звонаря", "Звонаря"),
    "embalmer": ("Путь Бальзамировщика", "Бальзамировщика"),
    "warden": ("Путь Смотрителя Маяка", "Смотрителя Маяка"),
    "archivist": ("Путь Архивариуса", "Архивариуса"),
    "thorn": ("Путь Терновника", "Терновника"),
    "chiromancer": ("Путь Хироманта", "Хироманта"),
    "broker": ("Путь Менялы", "Менялы"),
    "vigil": ("Путь Ночного Дозора", "Дозора"),
    "weaver": ("Путь Ткача", "Ткача"),
    "masker": ("Путь Лицедея", "Лицедея"),
    "limner": ("Путь Портретиста", "Портретиста"),
    "smokehand": ("Путь Дымной Руки", "Дымной Руки"),
    "undertaker": ("Путь Гробовщика", "Гробовщика"),
    "suffragan": ("Путь Викария", "Викария"),
    "ironwright": ("Путь Железных Дел", "Железных Дел"),
    "barber": ("Путь Цирюльника", "Цирюльника"),
    "clockkeeper": ("Путь Хранителя Часов", "Хранителя Часов"),
    "moth": ("Путь Мотылька", "Мотылька"),
    "surveyor": ("Путь Землемера", "Землемера"),
    "perfumer": ("Путь Парфюмера", "Парфюмера"),
}

# Прежние ключи путей (для старых сохранений) -> оригинальный Путь того же духа
_LEGACY_PATHS = {
    "fool": "seer",
    "door": "glassblower",
    "error": "smokehand",
    "visionary": "masker",
    "sun": "suffragan",
    "tyrant": "warden",
    "white_tower": "archivist",
    "hanged_man": "bellringer",
    "darkness": "vigil",
    "death": "undertaker",
    "twilight_giant": "thorn",
    "demoness": "perfumer",
    "red_priest": "ironwright",
    "hermit": "chiromancer",
    "paragon": "clockkeeper",
    "wheel_of_fortune": "moth",
    "mother": "barber",
    "moon": "broker",
    "abyss": "smokehand",
    "prisoner": "weaver",
    "black_emperor": "broker",
    "arbiter": "surveyor",
    "chained": "weaver",
    "justiciar": "surveyor",
}
# Новый Путь -> прежний канонический ключ, чей числовой каркас он копирует
# (кость хитов, спасброски, профильные статы, кости и ветки "a"/"b" по Кругам).
_TEMPLATE_OF: dict[str, str] = {
    "seer": "fool",
    "glassblower": "door",
    "bellringer": "hanged_man",
    "embalmer": "death",
    "warden": "tyrant",
    "archivist": "white_tower",
    "thorn": "twilight_giant",
    "chiromancer": "hermit",
    "broker": "moon",
    "vigil": "darkness",
    "weaver": "prisoner",
    "masker": "visionary",
    "limner": "error",
    "smokehand": "error",
    "undertaker": "death",
    "suffragan": "sun",
    "ironwright": "red_priest",
    "barber": "mother",
    "clockkeeper": "paragon",
    "moth": "wheel_of_fortune",
    "surveyor": "arbiter",
    "perfumer": "demoness",
}

def _action_word(act: str) -> str:
    """Человеческая подпись типа действия для описаний умений."""
    return {
        "action": "Действием",
        "bonus": "Бонусным действием",
        "reaction": "Реакцией",
        "passive": "Пассивно",
    }.get(act, "Действием")


def _tier_text(kind: str, data: tuple, idx: int, gen: str) -> tuple:
    """Собирает умение Круга: оригинальное название и описание, числа — из шаблона."""
    act, save, dice = data[1], data[2], data[3]
    rider = _RIDERS[idx]
    if kind == "core":
        name = f"{_NOUN_CORE[idx]} {gen}"
        if dice:
            desc = (
                f"Обрушивает на цель {dice} + модификатор урона эссенцией; при провале "
                f"спасброска {rider}."
            )
        else:
            desc = f"Пассивно поддерживает форму: {rider}, пока вы держите Круг."
    elif kind == "a":
        name = f"{_NOUN_A[idx]} {gen}"
        if dice:
            desc = (
                f"{_action_word(act)} даёт {dice} + модификатор здоровья или урона "
                f"и накладывает эффект: {rider}."
            )
        else:
            desc = "Полностью избегает урона одной атаки, оставляя за собой лишь пепельный контур."
    else:
        name = f"{_NOUN_B[idx]} {gen}"
        if dice:
            desc = f"Спасбросок: наносит {dice} + модификатор урона по площади и {rider}."
        else:
            desc = f"Пассивно: +{idx + 1} к Защите и преимущество на спасброски против контроля."
    return (name, act, save, dice, desc)


def _make_path(name: str, gen: str, template: str) -> dict:
    """Путь с оригинальным лором и числовым каркасом шаблона из базового пакета."""
    src = _base.PATHWAYS[template]
    tiers: dict[int, dict] = {}
    for idx, seq in enumerate(SEQUENCES):
        src_tier = src["tiers"][seq]
        tiers[seq] = {
            "core": _tier_text("core", src_tier["core"], idx, gen),
            "choice_a": _tier_text("a", src_tier["choice_a"], idx, gen),
            "choice_b": _tier_text("b", src_tier["choice_b"], idx, gen),
        }
    return {
        "name": name,
        "bone": src.get("bone", 8),
        "stat": src.get("stat", "int"),
        "saves": list(src.get("saves", [])),
        "tiers": tiers,
    }


PATHWAYS: dict[str, dict] = {
    key: _make_path(name, gen, _TEMPLATE_OF.get(key, key))
    for key, (name, gen) in _PATH_SPECS.items()
}

# Синонимы: прежние ключи сохраняют СВОЙ числовой каркас (полный паритет с
# пакетом lotm), но показывают оригинальное название Пути.
PATHWAY_ALIASES: dict[str, str] = dict(_LEGACY_PATHS)

for _alias, _new_key in PATHWAY_ALIASES.items():
    _name, _gen = _PATH_SPECS[_new_key]
    PATHWAYS[_alias] = _make_path(_name, _gen, _alias)


def path_name(path: str) -> str:
    return PATHWAYS.get(path, {}).get("name", path)


FORBIDDEN_PATHWAYS: dict[str, list[str]] = {}


def paths_for_faction(faction: str = "") -> list[str]:
    return [p for p in PATHWAYS.keys() if p not in PATHWAY_ALIASES]


def get_allowed_pathways(faction_key: str = "") -> list[str]:
    """Возвращает все 22 каноничных Пути без фракционных ограничений."""
    return [p for p in PATHWAYS.keys() if p not in PATHWAY_ALIASES]


def tier_data(path: str, sequence: int) -> dict:
    """Данные тира Круга для пути."""
    return PATHWAYS.get(path, {}).get("tiers", {}).get(sequence, {})


def _ability(data: tuple, seq: int, kind: str, path: str) -> dict:
    name, act, save, dice, desc = data
    tier = TIER_OF_SEQUENCE.get(seq, 0)
    return {
        "name": name,
        "action": act,
        "action_label": action_label(act),
        "save": save,
        "dice": dice,
        "desc": desc,
        "sequence": seq,
        "tier": tier,
        "kind": kind,
        "path": path,
        "slot_rank": SLOT_RANK_OF_TIER.get(tier, 0),
        "cost": 0 if act == "passive" else SLOT_RANK_OF_TIER.get(tier, 0),
    }


def abilities_for_build(path: str, choices: dict[str, str]) -> list[dict]:
    """Собирает полный список умений билда (choices: {"9": "a"|"b", ...})."""
    out: list[dict] = []
    for seq in SEQUENCES:
        td = tier_data(path, seq)
        if not td:
            continue
        choice = choices.get(str(seq))
        if choice is None:
            continue
        core = td.get("core")
        if core:
            out.append(_ability(core, seq, "core", path))
        branch = td.get("choice_a" if choice == "a" else "choice_b")
        if branch:
            out.append(_ability(branch, seq, choice, path))
    return out


def action_label(act: str) -> str:
    return {
        "action": "⚔️ Основное (Action)",
        "bonus": "⚡ Бонусное (Bonus)",
        "reaction": "🛡 Реакция (Reaction)",
        "passive": "👁 Пассивно (Passive)",
    }.get(act, act)


PATHWAY_GROUPS: dict[str, list[str]] = {
    "group_seers": ["seer", "chiromancer", "limner"],
    "group_artisans": ["glassblower", "clockkeeper", "ironwright"],
    "group_keepers": ["archivist", "surveyor", "broker"],
    "group_night": ["vigil", "thorn", "undertaker"],
    "group_social": ["masker", "perfumer", "broker"],
    "group_craft": ["weaver", "smokehand", "barber"],
    "group_bells": ["bellringer", "suffragan", "embalmer"],
    "group_tide": ["warden", "moth"],
}
GROUP_OF_PATH: dict[str, str] = {p: g for g, paths in PATHWAY_GROUPS.items() for p in paths}


def sibling_paths(path: str) -> list[str]:
    """Смежные пути внутри группы (для смены пути на 4-м Круге)."""
    group = GROUP_OF_PATH.get(path)
    if not group:
        return []
    return [p for p in PATHWAY_GROUPS[group] if p != path]


def pathway_stat_bonus(path: str) -> dict[str, int]:
    """Bounded Accuracy: +2 к первой профильной характеристике и +1 ко второй."""
    raw = PATHWAYS.get(path, {}).get("stat", "int")
    parts = [s.strip() for s in raw.split("/") if s.strip()]
    if not parts:
        parts = ["int"]
    bonuses: dict[str, int] = {parts[0]: 2}
    if len(parts) > 1:
        bonuses[parts[1]] = bonuses.get(parts[1], 0) + 1
    else:
        bonuses["wis" if parts[0] != "wis" else "int"] = 1
    return bonuses


def hp_factor(sequence: int) -> int:
    """Суммарный множитель HP по текущему Кругу (Круг 9 = 2 ... Круг 4 = 12)."""
    return HP_FACTOR_BY_SEQUENCE.get(int(sequence or 9), 2)


def spell_slots_for(sequence: int, feats: list[str] | None = None) -> dict[int, int]:
    """Ячейки эссенции по текущему Кругу (с учётом черт)."""
    slots = dict(SLOTS_BY_SEQUENCE.get(sequence, {}))
    if feats and "deep_sea" in feats:
        for rank in (1, 2):
            if rank in slots:
                slots[rank] += 1
    if feats and "sefirot_aura" in feats:
        for rank in (3, 4):
            if rank in slots:
                slots[rank] += 1
    return slots


def max_hp_for(path: str, sequence: int, con_mod: int, feats: list[str] | None = None) -> int:
    """Максимум HP = множитель Круга × K, где K = 4 + кость хитов + мод. ТЕЛ."""
    seq = int(sequence or 9)
    bone = PATHWAYS.get(path, {}).get("bone", 8)
    if isinstance(bone, str):
        bone = int(str(bone).lstrip("d"))
    k = 4 + bone + con_mod
    hp = hp_factor(seq) * k
    if feats and "inhuman_vitality" in feats:
        hp += 3 * OPEN_TIERS.get(seq, 1)
    return max(hp, 1)


def prof_bonus(sequence: int) -> int:
    return PROF_BY_SEQUENCE.get(sequence, 2)


def count_skills(sequence: int) -> int:
    """Всего скиллов пути у игрока: 2 за каждый открытый тир."""
    return 2 * OPEN_TIERS.get(int(sequence or 9), 1)


# ---------------------------------------------------------------------------
# Названия Кругов (9 -> 0) для всех 22 путей
# ---------------------------------------------------------------------------

_TITLE_LADDER = ["Послушник", "Подмастерье", "Резчик", "Хранитель", "Мастер",
                 "Надзиратель", "Архивариус", "Приор", "Патриарх", "Владыка"]

SEQUENCE_TITLES: dict[str, dict[int, str]] = {}
for _k, _spec in _PATH_SPECS.items():
    _gen = _spec[1]
    SEQUENCE_TITLES[_k] = {seq: f"{_TITLE_LADDER[i]} {_gen}" for i, seq in enumerate(SEQUENCES)}
    for _al, _base in PATHWAY_ALIASES.items():
        if _base == _k:
            SEQUENCE_TITLES[_al] = SEQUENCE_TITLES[_k]

# ---------------------------------------------------------------------------
# Особые механики путей (активируются в /abilities)
# ---------------------------------------------------------------------------

PATHWAY_MECHANICS: dict[str, dict] = {
    "seer": {"name": "Взгляд за Пепельный Занавес", "resource": "Пепельные метки", "max_base": 3, "dice": "2d8", "effect": "Ясновидение: {dmg} психического урона, +2 к Защите и 1 стак «Отметки» (на 3 стаках цель парализована)."},
    "glassblower": {"name": "Отливка Пепельного Стекла", "resource": "Стеклянные линзы", "max_base": 3, "dice": "2d8", "effect": "Телепорт-перелив: +3 Защиты и {dmg} чистого урона стеклянными осколками."},
    "bellringer": {"name": "Похоронный Перебор", "resource": "Удары колокола", "max_base": 3, "dice": "2d8", "effect": "Звон ломает волю: {dmg} психического урона, помеха на следующую атаку врага."},
    "embalmer": {"name": "Бальзам Неподвижности", "resource": "Флаконы бальзама", "max_base": 3, "dice": "2d8", "effect": "Мумификация: {dmg} некротического урона и обездвиживание до конца раунда."},
    "warden": {"name": "Луч Маяка", "resource": "Заряды лампы", "max_base": 3, "dice": "2d10", "effect": "Прожектор: {dmg} урона светом, снимает невидимость и ослепляет (спасбросок ТЕЛ)."},
    "archivist": {"name": "Точная Ссылка", "resource": "Карточки каталога", "max_base": 3, "dice": "2d8", "effect": "Дедукция: {dmg} урона, +3 к попаданию и +2 к следующему спасброску."},
    "thorn": {"name": "Терновый Размах", "resource": "Шипы", "max_base": 3, "dice": "2d10", "effect": "Шипованный удар: {dmg} колющего урона и кровотечение 1d6 на 2 раунда."},
    "chiromancer": {"name": "Чтение Ладони", "resource": "Маятники", "max_base": 3, "dice": "2d6", "effect": "Предвидение: {dmg} урона, преимущество на следующий ход, снижение Сл врага на 2."},
    "broker": {"name": "Сделка с Изнанкой", "resource": "Векселя", "max_base": 3, "dice": "2d8", "effect": "Контракт: крадёт {dmg} здоровья врага и превращает его в ваши временные ОЗ."},
    "vigil": {"name": "Ночной Патруль", "resource": "Свистки", "max_base": 3, "dice": "2d8", "effect": "Засада: {dmg} урона из тени, враг лишён реакции до конца раунда."},
    "weaver": {"name": "Плетение Узла", "resource": "Нити", "max_base": 3, "dice": "2d8", "effect": "Стяжка: {dmg} урона и опутывание (спасбросок СИЛ для освобождения)."},
    "masker": {"name": "Маска Собеседника", "resource": "Маски", "max_base": 3, "dice": "2d8", "effect": "Внушение: {dmg} психического урона и очарование на 1 раунд."},
    "limner": {"name": "Оживший Портрет", "resource": "Краски", "max_base": 3, "dice": "2d8", "effect": "Холст-двойник: {dmg} урона и перенос половины полученного урона в портрет."},
    "smokehand": {"name": "Дымный Карман", "resource": "Дымовые капсулы", "max_base": 3, "dice": "2d6", "effect": "Кража в дыму: {dmg} урона, крадёт +2 Защиты цели до конца раунда."},
    "undertaker": {"name": "Обряд Погребения", "resource": "Лопаты", "max_base": 3, "dice": "2d10", "effect": "Могильный удар: {dmg} некротического урона, нельзя лечить цель 2 раунда."},
    "suffragan": {"name": "Проповедь Милосердия", "resource": "Приходские печати", "max_base": 3, "dice": "2d8", "effect": "Отпущение: лечит {dmg} ОЗ себе или союзнику и снимает 1 негативный статус."},
    "ironwright": {"name": "Заклёпка Гнева", "resource": "Заклёпки", "max_base": 3, "dice": "2d10", "effect": "Кузнечный натиск: {dmg} урона, цель отброшена и оглушена при провале ТЕЛ."},
    "barber": {"name": "Скальпель и Микстура", "resource": "Флаконы", "max_base": 3, "dice": "2d8", "effect": "Двойной приём: {dmg} лечения союзнику или урона врагу на выбор."},
    "clockkeeper": {"name": "Остановка Маятника", "resource": "Заводные ключи", "max_base": 3, "dice": "2d8", "effect": "Пауза: {dmg} урона, цель теряет бонусное действие на 1 раунд."},
    "moth": {"name": "Зов Мотылька", "resource": "Свечи", "max_base": 3, "dice": "2d8", "effect": "Приманка: {dmg} психического урона и принудительное движение цели к вам."},
    "surveyor": {"name": "Разметка Границы", "resource": "Вешки", "max_base": 3, "dice": "2d8", "effect": "Граница: {dmg} урона при пересечении и +2 вашей Защите внутри зоны."},
    "perfumer": {"name": "Амбра Забвения", "resource": "Ампулы", "max_base": 3, "dice": "2d8", "effect": "Аромат подчинения: {dmg} психического урона, помеха на спасброски врага."},
}


def pathway_mechanic_for(path: str, sequence: int = 9) -> dict:
    """Особая механика пути с учётом Круга."""
    base = PATHWAY_MECHANICS.get(path, {}).copy()
    if not base:
        return {}
    tier = OPEN_TIERS.get(int(sequence or 9), 1)
    multiplier = max(1, tier // 3 + 1)
    base["dice"] = f"{2 * multiplier}d8" if base.get("dice", "").endswith("d8") else f"{2 * multiplier}d10"
    base["max_base"] = int(base.get("max_base", 3)) + (1 if tier >= 6 else 0)
    return base


# ---------------------------------------------------------------------------
# Заповеди Метода Отыгрыша (по одному принципу на путь)
# ---------------------------------------------------------------------------

ACTING_PRINCIPLES: dict[str, str] = {
    "seer": "Наблюдай, прежде чем вмешаться: каждый вывод должен быть оплачен чужой невнимательностью.",
    "glassblower": "Держи форму горячей и хрупкой одновременно: ломай стекло, когда оно уже в чужой руке.",
    "bellringer": "Ты звонишь по чужим грехам — никогда не по своим, иначе колокол ответит твоим именем.",
    "embalmer": "Сохраняй то, что должно было исчезнуть, и торгуй памятью тела.",
    "warden": "Свет обязан гореть: пока горит лампа, ты отвечаешь за каждую тень в её круге.",
    "archivist": "Всё уже записано — твоя задача лишь найти нужную страницу раньше других.",
    "thorn": "Твой гнев должен быть регулярным и предсказуемым, как колючая изгородь.",
    "chiromancer": "Никогда не читай собственную руку: линии на ней зависят от того, кому ты врёшь.",
    "broker": "Каждая услуга — вексель; прощай долги только тем, чью смерть уже оплатили.",
    "vigil": "Ты не спасаешь — ты фиксируешь. Порядок важнее жалости.",
    "weaver": "Свяжи врага с его собственным желанием и отпусти: он останется на месте сам.",
    "masker": "Искренность — тоже роль. Играй её так, чтобы никто не заметил смены костюма.",
    "limner": "Рисуй людей такими, какими их запомнит заказчик, и бери плату за сходство.",
    "smokehand": "Никогда не бери больше, чем можно уронить без звука.",
    "undertaker": "Провожай мёртвых уважительно и считай их карманы только после отпевания.",
    "suffragan": "Обещай рай каждому, но проверяй, кто уже побывал в аду.",
    "ironwright": "Куй на совесть: оружие запоминает, кто его держал в страхе.",
    "barber": "Режь ровно и лечи честно — скальпель не прощает суеты.",
    "clockkeeper": "Никогда не опаздывай к собственному сроку: часы в Вестбридже слышат долги.",
    "moth": "Иди на свет и запоминай, кто его зажёг.",
    "surveyor": "Граница существует, пока ты стоишь на её линии.",
    "perfumer": "Запах — это обещание, которое невозможно вернуть.",
}

# Прежние ключи путей получают ту же заповедь и ту же особую механику,
# что и их оригинальный Путь — старые сохранения в bot.db работают без миграции.
for _alias, _new_key in PATHWAY_ALIASES.items():
    PATHWAY_MECHANICS.setdefault(_alias, PATHWAY_MECHANICS[_new_key])
    ACTING_PRINCIPLES.setdefault(_alias, ACTING_PRINCIPLES[_new_key])

# ---------------------------------------------------------------------------
# Черты Клятвенного (технические ключи совпадают с пакетом lotm —
# правила в rules.py/h_perks.py/h_shop.py читают их без правок)
# ---------------------------------------------------------------------------

FEATS: dict[str, dict] = {
    "deep_sea": {
        "name": "Глубина Пепельного Моря",
        "desc": "+ 1 дополнительная ячейка эссенции 1-го и 2-го ранга.",
    },
    "sealed_artifact_attack": {
        "name": "Реликвия Изнанки (Атака)",
        "desc": "Бонусным действием раз за бой наносит 1d6 × открытый Круг чистого урона любой цели (от 1d6 на Круге 9 до 6d6 на Круге 4), отнимая 1d6 здоровья у владельца.",
    },
    "sealed_artifact_defense": {
        "name": "Реликвия Изнанки (Защита)",
        "desc": "Постоянный бонус + 2 к Защите, но помеха на проверки Скрытности.",
    },
    "method_of_rehearsal": {
        "name": "Метод Отыгрыша (Мастерство)",
        "desc": "+ 1 к Сл всех ваших спасбросков и + 1 к броскам попадания способностями.",
    },
    "inhuman_vitality": {
        "name": "Нечеловеческая Живучесть",
        "desc": "Максимальное здоровье увеличивается на + 3 за каждый открытый Круг.",
    },
    "mythical_anchor": {
        "name": "Якоря Клятвы",
        "desc": "Максимальный Рассудок повышен на +20, а потеря Рассудка от божественных способностей и Формы Владыки снижена вдвое.",
    },
    "sefirot_aura": {
        "name": "Отблеск Пепельного Света",
        "desc": "+2 к Сл всех спасбросков ваших способностей и +1 дополнительная ячейка эссенции 3-го и 4-го ранга.",
    },
    "historical_void_walk": {
        "name": "Шаг сквозь Пепел",
        "desc": "Раз за бой при получении урона позволяет мгновенно восстановить 3d10 ОЗ и сбросить с себя все негативные состояния.",
    },
    "law_of_convergence": {
        "name": "Закон Схождения Линий",
        "desc": "Ваши профильные характеристики Пути получают постоянный бонус +2 (вплоть до капа 30), а критический удар способностями срабатывает чаще.",
    },
    "otherworldly_sense": {
        "name": "Чутьё Изнанки",
        "desc": "+ 5 к инициативе, персонажа невозможно застать врасплох, видит невидимых существ.",
    },
}


# ---------------------------------------------------------------------------
# 16 предысторий Вестбриджа
# ---------------------------------------------------------------------------

_SHARED_HOOK = "Профессиональный опыт, связи и интуиция в своём ремесле"
_SHARED_INSP = "За яркий отыгрыш профессии и её связей — +5% Рассудка"

BACKGROUNDS: dict[str, dict] = {
    "detective": {"name": "🔍 Частный дознаватель", "stat_bonus": {}, "free_skill": "investigation",
                  "check_bonus": {"investigation": 1, "insight": 1}, "gold": 40,
                  "gear": "Записная книжка с шифром, дубовый корешок, латунный складной нож",
                  "lore": "Ты три года выписывал в блокнот адреса и долги клиентов, пока один из них не прислал вызов в пустой дом на Мокрой набережной. С тех пор ты знаешь: у любого исчезновения есть счёт.",
                  "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                  "desc": "+1 ИНТ, +1 МУД | Владение: Криминалистика и Анализ | +2 к Криминалистике и Проницательности | Старт: 40 фунтов."},
    "noble": {"name": "🎩 Обедневший дворянин", "stat_bonus": {}, "free_skill": "performance",
              "check_bonus": {"performance": 1, "persuasion": 1}, "gold": 65,
              "gear": "Фамильный перстень, трость со скрытым клинком, вексель Вестбриджского банка",
              "lore": "Твой род держал мельницы на реке, пока пепельный туман и биржевая паника не съели закладные. Осталась фамилия, долги и сейф, где лежит рецепт первого эликсира.",
              "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
              "desc": "+2 ХАР | Владение: Светский Этикет | +2 к Этикету и Убеждению | Старт: 65 фунтов."},
    "scholar": {"name": "🎓 Академик-архивист", "stat_bonus": {}, "free_skill": "history",
                "check_bonus": {"history": 1, "arcana": 1}, "gold": 35,
                "gear": "Словарь герметических формул, пропуск в закрытый архив, пенсне",
                "lore": "Ты каталогизировал дела Оценочной палаты, пока не нашёл подлинник, где Акту Тринадцатого часа ещё не успели стереть треть страницы.",
                "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                "desc": "+1 ИНТ, +1 ХАР | Владение: История Эпох | +2 к Истории и Оккультизму | Старт: 35 фунтов."},
    "smuggler": {"name": "🗡 Контрабандист каналов", "stat_bonus": {}, "free_skill": "sleight_of_hand",
                 "check_bonus": {"sleight_of_hand": 1, "stealth": 1}, "gold": 35,
                 "gear": "Отмычки, сапожный нож, свинцовая капсула для эликсиров",
                 "lore": "Ночные баржи, таможенные взятки и склады под причалами. Однажды в твой груз вместо табака попал флакон с переливающейся жидкостью — и за ним пришли.",
                 "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                 "desc": "+1 ЛОВ, +1 ТЕЛ | Владение: Ловкость рук | +2 к Ловкости рук и Скрытности | Старт: 35 фунтов."},
    "veteran": {"name": "🎖 Ветеран колониальных войн", "stat_bonus": {}, "free_skill": "firearms",
                "check_bonus": {"firearms": 1, "brawling": 1}, "gold": 20,
                "gear": "Офицерский револьвер, траншейный кастет, фляга крепкого рома",
                "lore": "Ты прошёл пороховой ад Южных колоний. Там, в джунглях, ты видел, как одна Тварь Изнанки разрывает роту — и решил, что такая сила должна принадлежать тебе.",
                "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                "desc": "+1 СИЛ, +1 ЛОВ | Владение: Стрельба | +2 к Стрельбе и Силовому напору | Старт: 20 фунтов."},
    "surgeon": {"name": "🩺 Подпольный хирург", "stat_bonus": {}, "free_skill": "medicine",
                "check_bonus": {"medicine": 1, "nature": 1}, "gold": 40,
                "gear": "Кожаный саквояж со скальпелями, хлороформ, нюхательная соль",
                "lore": "К тебе приносили тех, кого нельзя вести в городскую больницу. Однажды на твоём столе умер пациент, чья кровь застыла стеклом.",
                "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                "desc": "+1 МУД, +1 ТЕЛ | Владение: Медицина | +2 к Медицине и Алхимии | Старт: 40 фунтов."},
    "acolyte": {"name": "🕯 Аколит Ордена Серого Маятника", "stat_bonus": {}, "free_skill": "religion",
                "check_bonus": {"religion": 1, "animal_handling": 1}, "gold": 20,
                "gear": "Серебряный ритуальный кинжал, маска собраний, свечи из сальной смеси",
                "lore": "Ты вырос среди шёпота подпольных молитв, ладана и зашифрованных проповедей. Эликсир ты выпил с благословения ложи — или украл у наставника, уходя.",
                "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                "desc": "+1 МУД, +1 ИНТ | Владение: Ритуалистика | +2 к Ритуалистике и Духовному зрению | Старт: 20 фунтов."},
    "watcher": {"name": "⚡ Дозорный Ночи", "stat_bonus": {}, "free_skill": "survival",
                "check_bonus": {"survival": 1, "perception": 1}, "gold": 15,
                "gear": "Фонарь с кожаным кожухом, тяжёлый клинок, мешочек очищенной соли",
                "lore": "Твоя жизнь прошла на границе непроглядного тумана, где каждая вспышка газа выхватывает силуэты. Ты знаешь: в темноте выживает тот, кто не паникует.",
                "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                "desc": "+1 СИЛ, +1 ТЕЛ | Владение: Выживание | +2 к Выживанию и Восприятию во тьме | Старт: 15 фунтов."},
    "broker": {"name": "📈 Биржевой маклер", "stat_bonus": {}, "free_skill": "persuasion",
               "check_bonus": {"persuasion": 1, "deception": 1}, "gold": 80,
               "gear": "Золотые часы, портфель с акциями пароходств, телеграфный шифр",
               "lore": "Ты делаешь деньги из слухов и чужой жадности. Заметив, что крупнейшие сделки в Вестбридже закрываются под гипнозом, ты купил билет в мир Клятвенных.",
               "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
               "desc": "+1 ИНТ, +1 ХАР | Владение: Убеждение | +2 к Убеждению и Обману | Старт: 80 фунтов и акции."},
    "medium": {"name": "🔮 Спиритический медиум", "stat_bonus": {}, "free_skill": "animal_handling",
               "check_bonus": {"animal_handling": 1, "insight": 1}, "gold": 30,
               "gear": "Колода карт Маятника, хрустальный маятник на цепи, флакон эфирных масел",
               "lore": "С детства ты слышал голоса за стеной мира и зарабатывал гаданием в полутёмных гостиных. После эликсира фальшивые сеансы стали пугающе точными.",
               "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
               "desc": "+2 МУД | Владение: Духовное зрение | +2 к Духовному зрению и Проницательности | Старт: 30 фунтов."},
    "illusionist": {"name": "🎭 Бродячий иллюзионист", "stat_bonus": {}, "free_skill": "acrobatics",
                    "check_bonus": {"acrobatics": 1, "deception": 1}, "gold": 25,
                    "gear": "Краплёные карты, дымовые шашки, фрак с двойными рукавами, грим",
                    "lore": "Балаганы и театры научили тебя управлять вниманием толпы. Люди смотрят туда, куда указывает рука, не замечая ни ножа в рукаве, ни настоящего фокуса.",
                    "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                    "desc": "+1 ЛОВ, +1 ХАР | Владение: Акробатика | +2 к Акробатике и Обману | Старт: 25 фунтов."},
    "inquisitor_ex": {"name": "⚖️ Отставной дознаватель управы", "stat_bonus": {}, "free_skill": "intimidation",
                      "check_bonus": {"intimidation": 1, "insight": 1}, "gold": 30,
                      "gear": "Стальные наручники, полицейский свисток, дубинка, чёрный плащ",
                      "lore": "Ты ломал самых упрямых на допросах, пока тебе не приказали закрыть глаза на ритуальное убийство важной персоны. Ты ушёл со службы, забрав улику и эликсир.",
                      "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                      "desc": "+1 ЛОВ, +1 МУД | Владение: Запугивание | +2 к Запугиванию и Проницательности | Старт: 30 фунтов."},
    "inventor": {"name": "⚙️ Инженер паровых механизмов", "stat_bonus": {}, "free_skill": "nature",
                 "check_bonus": {"nature": 1, "firearms": 1}, "gold": 35,
                 "gear": "Капсюльный пистолет, набор точных инструментов, чертёжный тубус",
                 "lore": "Среди грохота поршней и медных котлов ты искал идеальный механизм. Когда физика уперлась в тупик, ты соединил паровую инженерию с запретной алхимией.",
                 "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                 "desc": "+1 ИНТ, +1 ЛОВ | Владение: Паровая Инженерия | +2 к Инженерии и Стрельбе | Старт: 35 фунтов."},
    "gambler": {"name": "🎲 Картёжник пароходов", "stat_bonus": {}, "free_skill": "deception",
                "check_bonus": {"deception": 1, "sleight_of_hand": 1}, "gold": 50,
                "gear": "Костяные кости, миниатюрный дерринджер, долговая расписка",
                "lore": "В прокуренных кают-компаниях ты ставил на кон всё и выходил сухим из воды. Свой эликсир ты выиграл в полночной партии у бледного незнакомца.",
                "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                "desc": "+1 ЛОВ, +1 ХАР | Владение: Обман | +2 к Обману и Ловкости рук | Старт: 50 фунтов."},
    "apothecary_bg": {"name": "🧪 Травник ночных кварталов", "stat_bonus": {}, "free_skill": "arcana",
                      "check_bonus": {"arcana": 1, "medicine": 1}, "gold": 30,
                      "gear": "Походная ступка, сонный эфир, противоядие, корень мандрагоры",
                      "lore": "В лавке на границе трущоб у тебя покупали сонные капли и яды без вопросов. Смешав редкие травы по чужому рецепту, ты сам сварил первый эликсир Возвышения.",
                      "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                      "desc": "+1 ИНТ, +1 МУД | Владение: Алхимия | +2 к Алхимии и Медицине | Старт: 30 фунтов."},
    "pit_fighter": {"name": "🥊 Боец подпольных рингов", "stat_bonus": {}, "free_skill": "brawling",
                    "check_bonus": {"brawling": 1, "athletics": 1}, "gold": 20,
                    "gear": "Свинцовые бинты, кожаный жилет, медальон чемпиона доков",
                    "lore": "В подвалах под пивоварнями ты зарабатывал кулаками под рёв пьяной толпы. Когда против тебя выпустили обезумевшего полумутанта, ты выстоял.",
                    "story_hook": _SHARED_HOOK, "inspiration_trigger": _SHARED_INSP,
                    "desc": "+2 СИЛ | Владение: Силовой напор | +2 к Силовому напору и Запугиванию | Старт: 20 фунтов."},
}

# ---------------------------------------------------------------------------
# 6 стартовых регионов (эпоха керосиновых фонарей, осень 1887 года)
# ---------------------------------------------------------------------------

STARTING_REGIONS: dict = {
    "tingen": {
        "name": "🌫 Вестбридж (графство Мерроу)",
        "location": "Вестбридж, улица Фонарщиков",
        "arc_ru": "Пепел над Вестбриджем: пережить первую ночь после эликсира, распутать дело о пропавшем маятнике и не попасться инспекторам Палаты.",
        "arc_en": "Ash over Westbridge: survive the first night after your elixir, untangle the missing-pendulum case, and evade the Chamber inspectors.",
        "opening_hook": (
            "Игрок только что выпил эликсир Возвышения 9-го Круга в съёмной комнате над аптекой Вестбриджа. "
            "За окном клубится пепельный туман, в кармане стартовый предмет предыстории, а на лестнице уже слышны шаги."
        ),
    },
    "backlund": {
        "name": "🏙 Кэнонбери (столица)",
        "location": "Кэнонбери, квартал Мостов и Ист-Энд",
        "arc_ru": "Золото и Смог Кэнонбери: сколотить состояние и влияние на бирже и в теневых салонах столицы накануне большого скандала.",
        "arc_en": "Gold and Smog of Canonbury: build wealth and power across the exchange and the city's secret salons.",
        "opening_hook": (
            "Игрок находится в огромном Кэнонбери (осень 1887 года): банки, биржа, парламентские интриги, "
            "фабричный дым и опасные трущобы Ист-Энда."
        ),
    },
    "trier": {
        "name": "🏛 Альтград (вольный город)",
        "location": "Альтград, университетский квартал",
        "arc_ru": "Мрамор и Шёпот Альтграда: древние архивы, дуэли профессоров и подпольные ложи вольного города.",
        "arc_en": "Marble and Whispers of Altgrad: ancient archives, professorial duels, and underground lodges.",
        "opening_hook": (
            "Игрок начинает в вольном городе Альтград — городе университетов, где запрещённые трактаты "
            "продают под прилавком, а старые ложи делят кафедры и кладбища."
        ),
    },
    "bayam": {
        "name": "⚓ Порт Морнсайд (архипелаг Сосен)",
        "location": "Архипелаг Сосен, порт Морнсайд",
        "arc_ru": "Вольница Соснового моря: захватить контроль над контрабандой, пиратскими маршрутами и затонувшими реликвиями.",
        "arc_en": "Lords of the Pine Sea: seize control of smuggling, pirate routes, and sunken relics in Mornside.",
        "opening_hook": (
            "Игрок начинает в тропическом порту Морнсайд на архипелаге Сосен: парусники и пароходы в гавани, "
            "пиратские капитаны в тавернах, реликвии Изнанки на чёрном рынке."
        ),
    },
    "feysac": {
        "name": "❄️ Фростхолд (Северный Доминион)",
        "location": "Северный Доминион, порт Фростхолд",
        "arc_ru": "Сталь Севера: выжить в суровой военной державе потомков великанов среди оружейных концернов и шпионских дуэлей.",
        "arc_en": "Steel of the North: thrive in a militaristic dominion amid weapons syndicates and espionage duels.",
        "opening_hook": (
            "Игрок начинает в заснеженном Фростхолде: в воздухе пахнет углём, порохом и сталью, "
            "в тени военных академий плетут сети агенты Палаты."
        ),
    },
    "forsaken": {
        "name": "⚡ Пепельные Пустоши",
        "location": "За Пепельным Занавесом — Пепельные Пустоши",
        "arc_ru": "Свет во Тьме: выжить в вечной ночи выжженного края, добыть черты Тварей и найти путь к Двору Пепельного Короля.",
        "arc_en": "Light in the Darkness: survive the eternal night of the Ashen Wastes and seek the Ashen King's Court.",
        "opening_hook": (
            "ХАРДКОРНЫЙ СТАРТ: Игрок начинает в Пепельных Пустошах за Занавесом. Небо чёрное, лишь вспышки "
            "молний освещают руины и Тварей в темноте. Каждая вылазка за стены — борьба за жизнь."
        ),
    },
}

# Календарь мировых событий осени 1887 г. (для «Вестника Эпохи» каждые 5 ходов)
WORLD_CLOCK_EVENTS: list = [
    "Октябрь 1887: Биржевой бум в Кэнонбери — синдикат паровых сталелитейных заводов Вестбриджа скупает акции, цены на металл скачут.",
    "Ноябрь 1887: В Сосновом море замечен корабль «Чёрный Тюльпан» контрабандистки Моры Трейси; цены на эликсирные реактивы в Морнсайде выросли вдвое.",
    "Ноябрь 1887: Потрясение в Вестбридже — раскрыт заговор вокруг реликвии 0-08 Оценочной палаты; инспекторы всех держав приведены в боевую готовность.",
    "Декабрь 1887: В Кэнонбери убит посол Республики Индис; между Доминионом и Республикой назревает дипломатический кризис.",
    "Январь 1888: Над столицей сгущается аномальный Великий Смог; акции угольных и фармацевтических компаний взлетают до небес.",
    "Февраль 1888: Слухи из Туманного моря — авантюрист Герман Воробей начал охоту на пиратских адмиралов архипелага.",
    "Март 1888: Орден Серого Маятника объявляет «Тихую неделю»: любые публичные ритуалы запрещены под угрозой изъятия эликсира.",
]

# ---------------------------------------------------------------------------
# WORLD_META — паспорт вселенной (единый плоский контракт для всех пакетов).
# Читается хендлерами и промптами: lotm.WORLD_META["..."] / lotm.term("beyonder", lang)
# ---------------------------------------------------------------------------

WORLD_META: dict = {
    "key": "original",
    "title_ru": "Хроники Пепельного Занавеса",
    "title_en": "Ashen Veil Chronicles",
    "title_genitive_ru": "Хроник Пепельного Занавеса",
    "title_genitive_en": "the Ashen Veil Chronicles",
    # Типографика мира: сказочное фэнтези получает Philosopher вместо гримуара.
    "font_theme": "high_fantasy",
    "tagline_ru": "Эпоха Керосиновых Фонарей, осень 1887 года: смог, латунь и шёпот из-за Занавеса.",
    "tagline_en": "The Gaslamp Era, Autumn 1887: smog, brass and whispers from beyond the Veil.",

    # Термины мира (подставляются вместо захардкоженных названий)
    "beyonder_ru": "Клятвенный",
    "beyonder_en": "Sworn",
    "beyonder_genitive_ru": "Клятвенного",
    "beyonder_genitive_en": "one of the Sworn",
    "beyonder_plural_ru": "Клятвенные",
    "beyonder_plural_en": "the Sworn",
    "pathway_ru": "Путь",
    "pathway_en": "Pathway",
    "pathway_plural_ru": "Пути",
    "pathway_plural_en": "Pathways",
    "sequence_ru": "Круг",
    "sequence_en": "Circle",
    "sequence_short_ru": "Кр.",
    "sequence_short_en": "Circ.",
    "potion_ru": "эликсир Возвышения",
    "potion_en": "Ascension elixir",
    "beyond_layer_ru": "Изнанка",
    "beyond_layer_en": "the Underside",
    "spirit_world_ru": "Изнанка",
    "spirit_world_en": "the Underside",
    "hub_ru": "Пепельный Занавес",
    "hub_en": "the Ashen Veil",
    "shop_ru": "Ложа Пепельного Занавеса",
    "shop_en": "the Ashen Veil Lodge",
    "order_ru": "Орден Серого Маятника",
    "order_en": "Order of the Gray Pendulum",
    "currency_ru": "шиллинги",
    "currency_en": "shillings",
    # Стартовая валюта для rules.starting_inventory (имя предмета и его описание).
    "starting_currency_name_ru": "серебряных шиллингов",
    "starting_currency_ru": "Чеканные серебряные шиллинги Вестбриджа с профилем Керосиновой Короны.",
    "era_ru": "Эпоха Керосиновых Фонарей",
    "era_en": "the Gaslamp Era",
    "digestion_ru": "усвоение эликсира",
    "digestion_en": "elixir digestion",
    "fate_token_ru": "Жетоны Маятника",
    "fate_token_en": "Pendulum Tokens",
    "artifact_ru": "Реликвия",
    "artifact_en": "Relic",
    "tarot_club_ru": "Орден Серого Маятника",
    "tarot_club_en": "Order of the Gray Pendulum",
    "tarot_club_genitive_ru": "Ордена Серого Маятника",
    "tarot_club_genitive_en": "the Order of the Gray Pendulum",

    # Дефолты для заглушек и стартовой локации
    "default_region": "tingen",
    "default_background": "detective",
    "default_location_ru": "Вестбридж, улица Фонарщиков",
    "default_location_en": "Westbridge, Lamplighters' Street",
    "default_arc_ru": "Расследовать странное происшествие в Вестбридже и усвоить эликсир Первого Круга.",
    "default_arc_en": "Investigate the strange affair in Westbridge and digest your First Circle elixir.",
    "welcome_ru": "Добро пожаловать в мир «Хроник Пепельного Занавеса»!",
    "welcome_en": "Welcome to the Ashen Veil Chronicles!",
    "scene_wait_ru": "Пепельный туман клубится, формируя сцену...",
    "scene_wait_en": "Ash fog swirls, shaping the scene...",
    "default_narrative_ru": "Ты стоишь на туманной улице Вестбриджа, прислушиваясь к шёпоту Изнанки.",
    "default_narrative_en": "You stand on a foggy Westbridge street, listening to the whisper of the Underside.",
    "wanderer_ru": "Странник Занавеса",
    "wanderer_en": "Wanderer of the Veil",
    "default_gear_ru": "Латунный револьвер и просмолённый плащ",
    "default_gear_en": "Brass revolver and tarred coat",
    "daily_case_ru": (
        "Вестбриджский вестник: у каналов найден труп без тени — за информацию платят медью, "
        "за молчание свинцом."
    ),
    "daily_case_en": (
        "Westbridge Herald: a shadowless corpse was pulled from the canals — they pay copper for "
        "information and lead for silence."
    ),

    # Системный сеттинг для промпта ИИ-Мастера (подставляется в STATIC_SYSTEM_PROMPT)
    "gm_setting_en": (
        "the original Victorian occult universe 'Ashen Veil Chronicles' (the Gaslamp Era, autumn 1887: "
        "industrial Westbridge and the capital Canonbury, Ascension elixirs that elevate a Sworn through "
        "the nine Circles, the Order of the Gray Pendulum, and the Ashen Veil that hides the Underside)"
    ),
    "gm_mode_canon_en": (
        "DARK VICTORIAN ORIGINAL MODE: gaslamp-noir, veiled occult bureaucracy, tense atmospheric investigation."
    ),
    "low_sanity_en": "Hear whispers from beyond the Ashen Veil; weave eerie hallucinations.",
    "lore_keywords_ru": ["аур", "тень", "занавес", "изнанк", "ритуал", "клятвен", "эликсир", "маятник", "пепел"],
}


def term(key: str, lang: str = "ru") -> str:
    """Термин выбранного мира: term('beyonder', 'en') -> 'Sworn'."""
    suffix = "_en" if str(lang).lower().startswith("en") else "_ru"
    return WORLD_META.get(key + suffix) or WORLD_META.get(key) or key
