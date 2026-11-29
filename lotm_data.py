"""Прозрачный прокси-модуль лора.

Все остальные файлы проекта по-прежнему делают `import lotm_data as lotm` и
обращаются к `lotm.PATHWAYS`, `lotm.SEQUENCE_TITLES`, `lotm.WORLD_META` и т.д.
Здесь выбирается конкретный пакет из папки `worlds/` по config.WORLD_PACK
("lotm" по умолчанию, либо "original"), и все его публичные имена
реэкспортируются в этот модуль.

Благодаря этому переключение сеттинга — одна строка в .env:
    WORLD_PACK=original
и ни rules.py, ни combat_engine.py, ни хендлеры менять не нужно.
"""
from __future__ import annotations

import config
from worlds import available_packs, load_pack

# --- выбор пакета -----------------------------------------------------------
_pack_module, WORLD_PACK = load_pack(getattr(config, "WORLD_PACK", "lotm"))

# --- реэкспорт всех публичных имён выбранного пакета -------------------------
for _name in dir(_pack_module):
    if not _name.startswith("__"):
        globals()[_name] = getattr(_pack_module, _name)

WORLD_PACK_AVAILABLE: list[str] = available_packs()

__all__ = [n for n in dir(_pack_module) if not n.startswith("_")] + [
    "WORLD_PACK",
    "WORLD_PACK_AVAILABLE",
]
