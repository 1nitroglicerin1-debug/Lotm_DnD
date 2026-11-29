"""Сменные слои лора (world packs) для LotM RPG.

Пакет — это модуль, который отдаёт полный набор справочников движка:
    SEQUENCES, TIER_OF_SEQUENCE, OPEN_TIERS, PROF_BY_SEQUENCE, HP_FACTOR_BY_SEQUENCE,
    SLOTS_BY_SEQUENCE, FEATS_AT_SEQUENCE, PATHWAYS, PATHWAY_ALIASES, PATHWAY_GROUPS,
    SEQUENCE_TITLES, PATHWAY_MECHANICS, ACTING_PRINCIPLES, BACKGROUNDS, STARTING_REGIONS,
    FEATS, ARTIFACT_ICONS, ARTIFACT_CURSES, WORLD_CLOCK_EVENTS, WORLD_META
и вспомогательные функции (path_name, tier_data, abilities_for_build, max_hp_for,
spell_slots_for, pathway_mechanic_for, roll_artifact_chassis, sibling_paths, term).

Доступные пакеты:
    lotm     — «Повелитель Тайн» (канон, Fifth Epoch)
    original — авторский викторианско-оккультный мир «Хроники Пепельного Занавеса»

Выбор пакета задаётся переменной окружения WORLD_PACK (см. config.py).
Технические ключи путей и числовая математика во всех пакетах совпадают 1:1,
поэтому rules.py, combat_engine.py и старые сохранения в bot.db работают
с любым пакетом без миграций.
"""
from __future__ import annotations

from importlib import import_module

PACKS: dict[str, str] = {
    "lotm": "worlds.lotm_pack",
    "original": "worlds.original_pack",
}
DEFAULT_PACK = "lotm"


def load_pack(name: str | None = None):
    """Импортирует модуль пакета по имени. Неизвестное имя -> дефолтный пакет."""
    key = (name or DEFAULT_PACK).strip().lower()
    module_path = PACKS.get(key)
    if module_path is None:
        module_path = PACKS[DEFAULT_PACK]
        key = DEFAULT_PACK
    return import_module(module_path), key


def available_packs() -> list[str]:
    """Список поддерживаемых ключей пакетов."""
    return list(PACKS)


__all__ = ["PACKS", "DEFAULT_PACK", "load_pack", "available_packs"]
