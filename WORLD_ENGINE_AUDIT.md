# WORLD ENGINE AUDIT — технический аудит AI RPG Engine и проект универсальных Rulesets

**Дата:** 30.11.2026
**Режим:** READ-ONLY (исходный код не изменялся, БД не мигрировала, деплой не запускался)
**Репозиторий:** `C:\Users\Максим\Desktop\project money`
**Git:** ветка `master`, HEAD `a8eb545` «UI: финальная полировка интерфейса перед деплоем (static/index.html)»
**Рабочее дерево:** чистое, кроме одного неотслеживаемого бэкапа `_backups/index_pre_ui_polish_2026-11.html`
**Прод:** https://creatureofnight.online (VPS 147.45.79.104, systemd `lotm-bot`, без Docker)

---

## 0. Главный вывод аудита (TL;DR)

**Универсализация уже начата и уже работает в проде.** В проекте с коммита `7c38e04` «Сменные миры (world packs)» существует слой лора `worlds/` + прозрачный прокси `lotm_data.py` + `config.WORLD_PACK`. Переключение сеттинга — одна строка в `.env`, при этом `rules.py`, `combat_engine.py`, хендлеры и БД не меняются.

То есть на сегодняшний день:

| Что уже есть | Что отсутствует |
|---|---|
| Слой **Lore** (миры, пути, предыстории, регионы, календарь) | Слой **Rules** (схема персонажа, прогрессия, ресурсы, способности, состояния как данные) |
| Прокси-модуль с реэкспортом имён пака | Контракт пака, версионирование ruleset |
| Тест паритета математики двух паков | Хранение `world_id` / `ruleset_version` в БД |
| Динамические термины в UI через `/api/meta` | Механика проверок/боя, отвязанная от D20 и от последовательностей |

**Ключевая проблема:** текущий world pack — это «пак лора с обязательной математикой LotM». Тест `test_world_packs.py::check_math_parity` **требует побитового совпадения** `SEQUENCES`, `TIER_OF_SEQUENCE`, `HP_FACTOR_BY_SEQUENCE`, `SLOTS_BY_SEQUENCE`, `PROF_BY_SEQUENCE`, `OPEN_TIERS`, `FEATS_AT_SEQUENCE`, `COOLDOWN_ROUNDS_SUB` между `lotm_pack` и `original_pack`, а также кубов умений и всех производных функций. Это архитектурная «страховка совместимости» — и одновременно **жёсткий потолок**: третий мир с культивацией физически не сможет стать паком, не сломав тест.

Отсюда стратегия: **не переписывать, а надстроить второй слой** — `Ruleset` рядом с существующим `WorldPack`, при этом LOTM мигрирует на новый слой последним или не мигрирует вовсе (через адаптер-legacy).

---

## 1. Реальная карта проекта

Python — ~12 760 строк в 32 модулях, `static/index.html` — 3 346 строк. Стек: aiogram 3 + FastAPI/uvicorn в одном `asyncio.gather` (`main.py`), SQLite (stdlib, WAL), LLM через OpenAI-совместимый прокси.

### 1.1 Слои

```
main.py ──► aiogram Dispatcher (13 роутеров) + uvicorn(web_app.app)
              │
              ├── h_admin, h_mute, h_shop ──────────────┐
              ├── h_build, h_promote, h_abilities, h_perk_cmd
              ├── h_encounter, h_combat, h_profile, h_dice, h_story
              │                                        │
              │        rules.py  ◄── lotm_data.py ◄── worlds/{lotm,original}_pack.py
              │            ▲                            │
              │        combat_engine.py                 └── lotm_paths_{a,b,c,d}.py
              │            ▲
              └──────── db.py (SQLite, async через asyncio.to_thread)
```

### 1.2 Модули: назначение, механики, LOTM-данные, универсальность, зависимости, риск

| Модуль | Стр. | Назначение | Механики | Данные LOTM напрямую | Универсальное ядро | Зависит от | Риск при выносе |
|---|---:|---|---|---|---|---|---|
| `config.py` | 82 | Настройки из `.env` | — | `WORLD_PACK` (выбор пака), экономика ходов | всё, кроме `WORLD_PACK` | — | низкий |
| `lotm_data.py` | 24 | **Прокси-модуль**: `load_pack(WORLD_PACK)` + `globals().update` всех публичных имён | — | косвенно весь лор | **это и есть точка расширения** | `config`, `worlds` | **средний** (24 других файла держат `import lotm_data as lotm`) |
| `rules.py` | 1050 | D20-математика, навыки, характеристики, инвентарь, условия, заклинания | `ability_mod`, `roll_d20`, `skill_check`, `saving_throw`, `sequence_max_hp`, `path_skills`, `apply_damage/heal`, `roll_expression` | `lotm.sequence_table()`, `PATHWAYS[].stat/saves/tiers`, `SEQUENCES`, `OPEN_TIERS`, `SLOT_RANK_OF_TIER`, `COOLDOWN_ROUNDS_SUB`, `FEATS_AT_SEQUENCE`, `PATHWAY_MECHANICS`, `backgrounds/regions` в `starting_inventory` | ~70% (D20, кубы, навыки, урон, инвентарь, условия) | `lotm_data` | **ВЫСОКИЙ** (самый связанный модуль; `path_skills` — гибрид механики и лора) |
| `combat_engine.py` | 313 | Один раунд боя: кастрит/механика пути/мифическая форма/умение/трюк + контратака | `run_round`, `act_skill`, `act_stunt`, `enemy_attack`, `_finish_victory`, `_gray_fog_save` | `sequence` (HP-фактор через rules), **`digestion` +3/+2 за победу**, **`sanity` −15 Серый Туман**, `PATHWAY_MECHANICS` через `_ctx`/`act_mech` | каркас раунда, урон, КД, помеха, исходы | `rules`, `lotm_data` | **средний** (зашитые +digestion и Серый Туман) |
| `db.py` | 986 | SQLite: CRUD персонажей, сессий сюжета, экономики ходов, логов | `_decode` (нормализация JSON), `_migrate_columns`/`_migrate_story_columns` (idempotent ALTER TABLE), `try_consume_turn` (атомарное списание) | **37 колонок `characters`, из них 11 LOTM-специфичных**; `location` DEFAULT 'Тинген, улица Железного Креста' | схема, `_decode`, миграции, экономика ходов | `config` | **средний** (но миграции уже безопасны и аддитивны) |
| `ui.py` | 278 | Карточка персонажа в Telegram, кнопки, уведомления | — | `from rules import ABILITIES, SKILLS`, `start_sequence`, `pathway` в карточке | каркас карточки/кнопок | `rules` | низкий |
| `h_perks.py` | 351 | Черты (feats) как механика: КД, инициатива, HP, реакции, счётчики боя | `ac_bonus`, `initiative_bonus`, `max_hp_bonus`, `roll_dice`, `on_combat_start`, `reset_combat_uses` | `PATHWAY_ALIASES`, `PATHWAY_MECHANICS.max_base`, `OPEN_TIERS` | частично (движок «черт» как модификаторов) | `lotm_data`, `db` | средний |
| `h_build.py` | 645 | 6-шаговый конструктор: имя → путь → статы (point-buy) → навыки → экспертиза → ветки → предыстория → регион → био | point-buy, валюты, ветки a/b | `PATHWAYS`, `BACKGROUNDS`, `STARTING_REGIONS`, `FEATS`, `PATHWAY_MECHANICS`, `spell_slots_for` | каркас визарда, point-buy, сборка `char_data` | `lotm_data`, `rules`, `h_perks`, `db`, `ui` | высокий по UI, низкий по данным |
| `h_promote.py` | 506 | Ритуал повышения Последовательности | `_apply_promote`: сжигает ячейки, пересчитывает HP, слоты, черты; сброс `sanity=100`/`digestion=0` | **`lotm.SEQUENCES`, `PATHWAY_TITLES`, `OPEN_TIERS`, `spell_slots_for`, `PATHWAYS[].saves`** | каркас пайплайна повышения | `lotm_data`, `rules`, `db` | **ВЫСОКИЙ** (это и есть «Rank Up»-движок, но полностью зашит под последовательности) |
| `h_abilities.py` | 551 | Список способностей, выбор ветки, выбор черты, каст (слоты), каст механики пути, мифическая форма | `_slot_pay`, `_cast_save_dc`, кулдауны через `COOLDOWN_ROUNDS_SUB` | 37 упоминаний `lotm.*` | каркас «каст → списание ресурса → эффект» | `lotm_data`, `rules`, `db`, `h_perks` | высокий |
| `h_story.py` | **1711** | Сердце игры: ИИ-Мастер, 3-слойная память, свободный ввод, бой в сюжете, дневник, режимы | `_call_ai_gm` (сборка промпта), `_apply_ai_memory_and_state`, `_scaled_digestion_gain`, `_classify_free_text`, `_fallback_scene`, `_spawn_enemy_for` | **максимум**: `ACTING_PRINCIPLES`, `SEQUENCE_TITLES`, `PATHWAY_MECHANICS`, `WORLD_META.*`, `WORLD_CLOCK_EVENTS`, `BACKGROUNDS`, `STARTING_REGIONS`, `roll_artifact_chassis`, `acting_gain`, `digestion`, `sanity`, зелья | ~60%: память, парсинг LLM-JSON, сцены, опции, последствия | `lotm_data`, `rules`, `combat_engine`, `h_perks`, `db`, `config` | **КРИТИЧЕСКИЙ** (монолит 1711 строк) |
| `h_combat.py` | 674 | Telegram-бой в чате: ОЗ, отдых, состояния, слоты, инициатива | `/hp`, `/rest`, `/cond`, `/slots` | `rules.CONDITIONS`, `lotm.spell_slots_for`, `lair_uses` | большая часть (ОЗ/отдых/состояния) | `rules`, `lotm_data`, `db` | средний |
| `h_dice.py` | 294 | `/roll`, `/check`, `/save`, `/init` вне сюжета | `roll_expression`, `parse_check_args` | нет | **почти 100%** | `rules`, `db` | низкий |
| `h_encounter.py` | 88 | Трекер инициативы в чате | — | нет | 100% | `db` | низкий |
| `h_shop.py` | 372 | Магазин ходов, VIP, Telegram Stars, Lava, Tribute | `PACKS`, пополнение, реф-награды | нет (`WORLD_META` только) | 100% | `db`, `config`, `web_app` | низкий |
| `h_profile.py` | 318 | `/me`, правка анкеты, модерация | — | `pathway`, `sequence` в карточке | каркас | `db`, `ui`, `rules` | низкий |
| `h_admin.py` | 519 | Админ-панель, выдачи, бан, god-mode | — | `sequence`/`start_sequence` | 95% | `db`, `config` | низкий |
| `web_app.py` | 954 | FastAPI: 14 эндпоинтов Mini App, initData, экономика, вебхук Lava (HMAC) | `/api/meta`, `/api/state`, `/api/story/*`, `/api/combat/action`, `/api/build_quick`, `/api/shop/*`, `/api/dev/cheat` | **50 упоминаний** `lotm.*` в `/api/meta`, `/api/state`, `build_quick` | контракт API, авторизация, платежи | все | высокий (но эндпоинты изолированы) |
| `static/index.html` | 3346 | SPA Mini App + **DemoApi** (оффлайн-режим при `file://`) | герой, сюжет, бой, конструктор, магазин, кузница, D20 на Canvas | **дублирует лор**: `FALLBACK_META` (стр. 1729), `DemoApi.PATHS` (стр. 2454 — 22 пути с описаниями), `BGS`, `REGIONS`, демо-инвентарь с револьвером и духовной солью | каркас UI, `api()`, `T()` термины | `web_app` (контракт) | средний (но это второй источник правды по лору) |
| `lotm_paths_a..d.py` | 1291 | Справочники `PATHS_{A,B,C,D}` (по 22 пути) | данные | **весь канон способностей** | — | — | низкий (чистые данные) |
| `lotm_restrictions.py` | 28 | Хардкод `ONCE_PER_BATTLE` / `SUMMON_KEYS` по `(path, seq, 'a'\|'b')` | исключения боя | **чистый LOTM** | — | — | низкий |
| `worlds/lotm_pack.py` | 777 | Пак LOTM: математика + 22 пути + 16 предысторий + 6 регионов + календарь + `WORLD_META` | — | канон | — | `lotm_paths_*` | — |
| `worlds/original_pack.py` | 798 | Пак «Хроники Пепельного Занавеса» — **авторский мир с той же математикой** | — | имитация структуры LotM | — | — | — |
| `worlds/__init__.py` | 47 | Реестр `PACKS = {"lotm", "original"}`, `load_pack` | — | — | ✅ точка расширения | — | — |
| `test_economy.py` | 169 | 13 тестов экономики (VIP, TOCTOU, реф) | — | — | ✅ | `db`, `config` | — |
| `test_payments.py` | 115 | 7 тестов платежей/HMAC | — | — | ✅ | `web_app` | — |
| `test_rules.py` | 234 | 33 теста правил | — | пути в фикстурах | ✅ | `rules` | — |
| `test_combat_engine.py` | 198 | 16 тестов боя (в т.ч. Серый Туман, digestion) | — | ✅ зависит | частично | `combat_engine` | — |
| `test_world_packs.py` | 178 | Контракт пака + **паритет математики** | — | ✅ **жёсткий** | — | `worlds` | — |

### 1.3 Реальный поток данных: от создания персонажа до изменения статов за ход

```
1. /build (h_build.py)
   FSM: имя → pathway (cb_pathway) → point-buy статы → навыки → экспертиза →
        ветки путь 9..0 (cb_choice) → background → region → bio
   ↓ сборка char_data (h_build.py ~670-715):
     spell_slots = lotm.spell_slots_for(seq, [])         ← LOTM-математика
     lair_uses   = h_perks.reset_combat_uses(char_data)  ← LOTM-математика
     class_resource = PATHWAY_MECHANICS[path]["max_base"]← LOTM-данные
   ↓ db.create_draft() → status='draft'
   ↓ модерация (h_admin / ui.refresh_cards) → status='approved'

2. /story (h_story.py cmd_story)
   db.get_story_session() → если нет, _render_or_start_story → _call_ai_gm(opening)
   ↓ _call_ai_gm собирает промпт:
     rules.path_skills(pathway_choices, sequence, start_sequence)   ← умения и их кубы
     lotm.SEQUENCE_TITLES[path][seq]                                ← название ступени
     lotm.ACTING_PRINCIPLES[path]                                   ← Метод Отыгрыша
     lotm.WORLD_META.gm_mode_canon_en / gm_setting_en               ← стиль Мастера
     lotm.WORLD_CLOCK_EVENTS[...] (каждый 5-й ход)                  ← календарь мира
     lotm.BACKGROUNDS[faction], lotm.STARTING_REGIONS[faction_perk]
     rules.get_passive_voices(c) (sanity ≤ 25 → голоса)
   ↓ ответ LLM (JSON): narrative, options[], acting_gain, digestion, hp_delta,
     sanity_delta, inventory_add/remove, new_clue, new_npc, summary_append,
     consequence_add, reward_artifact, current_arc, location

3. Применение хода (_apply_ai_memory_and_state, стр. 1025-1167):
   acting_gain → _scaled_digestion_gain(seq, raw, roll_success)   ← ЛОТМ-формула (1..3%, 0 при провале)
   digestion = min(100, digestion + Δ)
   reward_artifact → lotm.roll_artifact_chassis(c)                ← ЛОТМ-шасси + проклятия
   inventory_add/remove → rules.apply_inventory_delta(c, ...)     ← универсально
   hp_delta → rules.apply_damage / apply_heal                     ← универсально
   sanity_delta → clamp(5..100)                                   ← ЛОТМ-ресурс
   ↓ db.update_character(hp, temp_hp, sanity, digestion, artifacts, inventory)
   ↓ 3-слойная память: summary (лимит 800/1600 VIP), clues (≤12), npcs (≤12),
     consequences (≤8, {target, event, threat 1..3, trigger}), history[-10:]

4. Бой в сюжете (_spawn_enemy_for → combat_engine.run_round)
   kind ∈ {cantrip | mech | myth | sk | stunt}
   ↓ act_skill: правила ячеек из rules.path_skills (slot_rank/slot_cost/cooldown)
   ↓ _finish_victory: digestion += 3 (seq≥7) или 2       ← ЛОТМ-правило
   ↓ HP ≤ 0 → _gray_fog_save: hp = max_hp/2, sanity −15  ← ЛОТМ-правило (Серый Туман)
   ↓ _persist_combat_outcome → db.update_character(hp, temp_hp, sanity, digestion, ...)

5. /promote (h_promote._apply_promote)
   требует digestion=100 → выбор нового пути при seq=5 (Wheel of Fortune) →
   списание ячеек → пересчёт max_hp (rules.sequence_max_hp) → spell_slots_for →
   sequences−1, sanity=100, digestion=0, level=OPEN_TIERS[seq], saves=PATHWAYS.saves →
   выдача черт по FEATS_AT_SEQUENCE → _(возможно) выбор ветки
```

**Вывод по потоку:** «универсальный позвоночник» уже чистый — `db.update_character` работает с плоскими полями-примитивами. Вся LOTM-специфика живёт в **вычислении** Δ-значений, а не в записи. Это отличная новость для миграции: достаточно перехватить слой расчёта.

---

## 2. Таблица LOTM-зависимостей

### 2.1 Прямые обращения (грепом по 32 `.py` + `index.html`)

| Сущность | `lotm_data`/пак | `rules.py` | `combat_engine` | `db.py` | `h_story` | `h_abilities` | `h_build` | `h_promote` | `h_perks` | `web_app` | `index.html` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `pathway` | ✅ | 22 | 7 | 7 | 37 | 37 | **49** | 27 | 7 | 50 | 25 |
| `sequence` | ✅ | 14 | 6 | 9 | **52** | 26 | 14 | **29** | 6 | 18 | 26 |
| `digestion` | ✅ | — | **3** | 3 | **12** | 5 | 1 | 2 | — | 4 | 18 |
| `acting_gain`/Метод Отыгрыша | ✅ | — | — | — | **17** | — | — | — | — | 3 | — |
| `sanity` | ✅ | **4** (голоса ≤25) | **7** | 5 | 21 | 8 | 1 | 1 | — | 8 | 19 |
| `potion`/зелье | ✅ | — | — | — | 8 | — | — | — | — | — | 1 |
| `skill`/`SKILLS` | частично | **1 ф-ция** | — | 6 | — | — | 3 | 3 | — | 3 | — |
| `abilities` (FEATS/PATHWAYS.tiers) | ✅ | 10 | ✅ | — | 1 | **11** | 3 | 3 | 2 | 3 | — |
| `inventory` | ✅ | 9 | — | 6 | 14 | — | — | — | — | **13** | — |
| `perk`/`feats` | ✅ | 15 | — | 2 | 9 | 7 | 5 | 6 | **22** | 10 | — |
| `consequences` | — | — | — | ✅ | ✅ | — | — | — | — | ✅ | ✅ |
| `NPC`/фракции | ✅ | — | — | 2 (JSON) | ✅ | — | — | — | — | — | — |

### 2.2 Скрытые зависимости (не находятся поиском имён)

| # | Где | Что именно | Почему скрыто |
|---|---|---|---|
| **S1** | `db.py:142,800` | `location TEXT DEFAULT 'Тинген, улица Железного Креста'` | Дефолт схемы — это **лор LOTM на уровне DDL**. Новый мир унаследует Тинген. |
| **S2** | `rules.py:304` | `SKILL_DOMAINS["nature"] = "паровые механизмы, алхимические составы, яды и машинерия Тингена"` | Описание навыка прямо вшивает мир. |
| **S3** | `rules.py:810` | `starting_inventory` → «золотые соверены Королевства Лоэн с профилем Георга III» | Инвентарь на старте — лор. |
| **S4** | `combat_engine.py:284-291` | `_finish_victory`: +3%/+2% digestion за победу | Правило прогрессии зашито в боевой движок. |
| **S5** | `combat_engine.py:294-301` | `_gray_fog_save`: Серый Туман, `hp=max_hp/2`, `sanity −15` | Смерть-спасение LOTM зашито в раунд. |
| **S6** | `h_story.py:1012` | `_scaled_digestion_gain`: 0 при провале; 1–3% по диапазонам seq | Формула прогрессии — функция в сюжетном хендлере. |
| **S7** | `h_story.py:441` | Классификатор риска: маркеры `["потусторонн", "высокопосл", "архибишоп", "епископ", "бог", "0 последовательн"]` | Словарь запретов = канон. |
| **S8** | `h_story.py:76` | Системный промпт: «Lore & Occult (История Эпох, Оккультизм и Зелья, Ритуалистика, Духовное зрение)» | **Канон живёт в тексте промпта**, не в данных. |
| **S9** | `h_story.py:1465,1479` | `Player Status: Sequence 9 Beyonder of Pathway '{name}'` | Формат промпта жёстко перечисляет оси LOTM. |
| **S10** | `h_story.py:1192-1300` | `_header_bar`/`_combat_kb`: `meta['beyonder_ru']`, «Когитация», «Ячейки духовности» | UI-строки прошиты мифологией. |
| **S11** | `lotm_restrictions.py` | `ONCE_PER_BATTLE` / `SUMMON_KEYS` по `(path, seq, 'a'\|'b')` | Отдельный файл-исключение, не покрытый контрактом пака. |
| **S12** | `static/index.html:1729-1741,2454-2510` | `FALLBACK_META`, `DemoApi.PATHS` (22 пути с описаниями), `BGS`, `REGIONS`, демо-инвентарь (револьвер, соль) | **Клиент хранит полную копию лора** для оффлайн-демо. |
| **S13** | `static/index.html:1993,2068` | `if (c.pathway === 'error' && seq > 4)` — спец-кейс пути Ошибки | Канон-исключение в JS. |
| **S14** | `h_build.py:36` | `START_SEQUENCE = 9` | Глобальная константа старта. |
| **S15** | `test_world_packs.py:112-156` | `check_math_parity` — требование идентичной математики | **Архитектурный замок**: не даёт новым мирам иметь свои формулы. |
| **S16** | `web_app.py:515-523` | `location`/`arc_ru` дефолты 'Тинген, улица Железного Креста' / 'Туман над Тингеном' | Дублирование лора в веб-слое. |

### 2.3 Классификация полей БД

`characters` — 37 колонок. Разбор:

| Категория | Колонки | Комментарий |
|---|---|---|
| **Идентичность** | `user_id`, `username`, `name`, `photo_id`, `bio`, `status`, `reject_reason`, `created_at`, `updated_at` | полностью универсально |
| **D20-база (универсально)** | `stats` (6 характеристик), `skills`, `saves`, `conditions`, `ac`, `hp`, `max_hp`, `temp_hp`, `hit_dice_left`, `spell_slots`, `inventory`, `recorded_skills` | переиспользуемо любым D20-миром |
| **LOTM-специфично** | `pathway`, `sequence`, `start_sequence`, `pathway_choices`, `digestion`, `sanity`, `artifacts`, `class_resource`, `faction_perk` | **9 колонок** |
| **Наследие / мусор** | `race`, `char_class` (перезаписывается как «Путь — Ступень»), `level` (= `OPEN_TIERS[seq]`), `faction` (помечено «устаревшее, всегда пусто»), `tp` (orphan, см. §7.3) | 5 колонок |
| **Общие «игровые» поля с LOTM-семантикой** | `lair_uses` (счётчики раз за бой, ключ `path_res`), `feats` (черты) | универсальные по форме, LOTM-по-смыслу |

`story_sessions` — 22 колонки. **Память полностью универсальна**: `summary`, `clues_json`, `npcs_json`, `history_json`, `options_json`, `consequences_json`, `current_arc`, `location`, `chapter`, `gm_mode`, `enemy_json`, `last_fail_json`. LOTM-специфичных полей **ноль** — только дефолт `location`. Это лучший слой для переноса как есть.

---

## 3. Разделение: ядро / LOTM / вариативное

### A. Универсальное игровое ядро (проверено по коду — реально можно переиспользовать)

| Механика | Модуль/функция | Готовность |
|---|---|---|
| Бросок кубов, парсер выражений (`2d6+3`) | `rules.roll_expression`, `DiceRoll`, `Term`, `MAX_DICE/MAX_SIDES` | ✅ 100% |
| D20-проверки, преимущество/помеха, крит | `rules.roll_d20`, `skill_check`, `saving_throw`, `initiative` | ✅ 95% (нужен интерфейс для не-D20) |
| Модификатор характеристики / мастерства | `rules.ability_mod`, `proficiency_bonus`, `skill_total` | ✅ 100% |
| Урон / лечение / временные HP | `rules.apply_damage`, `apply_heal` | ✅ 100% |
| Состояния | `rules.CONDITIONS` (15 D&D-состояний), `resolve_condition` | ✅ 90% (набор надо сделать расширяемым) |
| Инвентарь | `rules.apply_inventory_delta`, `starting_inventory` | ✅ 80% (стартовый набор — лор) |
| Черты как модификаторы | `h_perks.ac_bonus/initiative_bonus/max_hp_bonus/save_extra` | ✅ 70% |
| Каркас боевого раунда | `combat_engine.run_round`, `enemy_attack`, `CombatOutcome` | ✅ 75% |
| NPC / фракции / регионы (формат) | `BACKGROUNDS`/`STARTING_REGIONS`/`FACTIONS` (dict-контракт) | ✅ формат |
| Трёхслойная память | `_apply_ai_memory_and_state` (summary/clues/consequences/npcs/history) | ✅ 90% |
| Сюжетная арка, опции, дневник | `_default_arc_for`, `_journal_text`, `options_json` | ✅ 85% |
| Сохранение/восстановление кампании | `db.get_story_session`/`update_story_session` | ✅ 100% |
| Экономика ходов / VIP / реф / платежи | `db.try_consume_turn`, `h_shop`, `web_app /api/webhook/lava` | ✅ 100% |
| Анти-чит капсулы (клампы) | `_decode`, `min/max` в `_apply_ai_memory_and_state` | ✅ 100% |

### B. LOTM-специфические механики (выносить только через интерфейс)

| Механика | Где | Комментарий |
|---|---|---|
| 22 Пути (+2 алиаса + группы + запреты) | `worlds/lotm_pack.PATHWAYS`, `PATHWAY_ALIASES`, `PATHWAY_GROUPS`, `FORBIDDEN_PATHWAYS`, `sibling_paths`, `get_allowed_pathways` | чистые данные ✅ |
| Последовательности 9–0 и тиры | `SEQUENCES`, `TIER_OF_SEQUENCE`, `OPEN_TIERS`, `SEQUENCE_OF_TIER` | ✅ данные, но **зашиты в логику** (см. ниже) |
| Ветки выбора на круге (`choice_a/b`, 10 тиров × 3 ветки) | `PATHWAYS[p]["tiers"][seq]` | ✅ данные |
| Переваривание зелий | `digestion` колонка + `_scaled_digestion_gain` + `_finish_victory` | ⚠️ логика в двух местах |
| Метод Отыгрыша | `ACTING_PRINCIPLES` (данные) + `acting_gain` в LLM-протоколе | ⚠️ протокол LLM LOTM-специфичен |
| Рецепты зелий | **отсутствуют в коде** (только текстом в промпте) | ❌ не реализовано как механика |
| Канонические способности | `lotm_paths_{a,b,c,d}.py` (1291 стр.) + `PATHWAY_MECHANICS` | ✅ данные |
| Специфические формулы прогрессии | `sequence_max_hp` (бонусы по `path=='mother' && ch1=='b'` и т.п.) | ❌ **хардкод в `rules.py` 37-57** |
| Рассудок | `sanity` колонка, `get_passive_voices` (≤25), Серый Туман, касты мифической формы | ⚠️ ресурс + 3 правила |
| Запечатанные артефакты | `roll_artifact_chassis`, `ARTIFACT_ICONS`, `ARTIFACT_CURSES` | ✅ формат универсален, данные — нет |
| Бейонд-статус в промпте | `h_story` строки 1465/1479, `WORLD_META.beyonder_*` | ❌ канон в тексте |
| Календарь мировых событий | `WORLD_CLOCK_EVENTS` (каждые 5 ходов) | ✅ данные |

### C. Механики, которые должны различаться между мирами

| Механика | Как LOTM делает сейчас | Как поддержать одним ядром |
|---|---|---|
| Шкала развития | 0..9, **убывающая** (9 — новичок, 0 — бог) | `Progression.track` = список ступеней с `order` и флагом `ascending` |
| Условия повышения | `digestion == 100` + ритуал + выбор пути | `Progression.requirements` = список предикатов вида `{resource: "digestion", op: ">=", value: 100}` |
| Ресурсы | `sanity` (0..100), `class_resource`, `spell_slots`, `lair_uses` | `Resources[]` с `{key, min, max, regen, on_rest}` |
| Способности | 3 ветки × 10 тиров, кубы + тип действия | `Abilities[]` с `{id, track_step, cost, cooldown, effect}` |
| Состояния | 15 D&D + Рассудок/Серый Туман | `Conditions[]` надстройка над `rules.CONDITIONS` |
| Бой | `cantrip / mech / myth / sk / stunt` | `Combat.kinds[]` — реестр стратегий, не if/elif |
| Проверки | D20 + модификатор + Сл | `Checks.kind`: `d20`, `dice_pool`, `percentile`, `threshold` |
| Уровни/классы | эмуляция через `level=OPEN_TIERS[seq]` | `Progression.track` с `levels` для LitRPG |
| Духовная энергия / мана / карма / коррупция | нет | `Resources[]` (тот же механизм) |
| Врождённые недостатки | `ARTIFACT_CURSES` (только артефакты) | `CharacterSchema.flaws[]` как пассивные `Modifiers` |

**Ключевой принцип:** LOTM = `progression` с 10 ступенями + 2 ресурса + 1 условие прорыва. Культивация = `progression` с 9 сферами + 1 ресурс + 1 условие + побочный эффект. LitRPG = `progression` с 100 уровнями и опытом. **Одна схема, разные данные.**

---

## 4. Предлагаемая архитектура Rulesets

### 4.1 Стратегическое решение: **не ломать `worlds/`, надстроить `rulesets/`**

Существующий контракт пака (`REQUIRED_ATTRS` — 30 атрибутов, `REQUIRED_FUNCS` — 16 функций) обслуживает **24 файла** через `import lotm_data as lotm`. Менять его — значит трогать всё.

Поэтому предлагается **двухслойная модель**:

```
Слой 1 (СЕЙЧАС, не трогаем):   lotm_data.py  ──►  worlds/{lotm,original}_pack.py   [Lore + математика LOTM]
Слой 2 (НОВЫЙ, надстройка):    rulesets/     ──►  lotm, cultivation, litrpg...    [Rules как данные]
```

`Ruleset` **наследует** математику пака, где она есть, и **декларирует** механику явно. Для LOTM ruleset становится **тонкой обёрткой** над существующим паком — ноль изменений в поведении.

### 4.2 Целевая структура

```
rulesets/
    __init__.py          # реестр: REGISTRY, load_ruleset(id, version), list_rulesets()
    schema.py            # dataclasses/Pydantic-схемы Ruleset (валидация, БЕЗ exec)
    validators.py        # проверка целостности пака (замена check_math_parity — мягкая)
    adapters/
        legacy_worldpack.py   # адаптер: WorldPack → Ruleset (LOTM идёт через него)
    builtin/
        lotm.py               # Ruleset LOTM = адаптер над worlds.lotm_pack
        cultivation.py        # демо-описание (только в ARCHITECTURE.md, не в проде)
    loader.py            # импорт по белому списку + кэш + версия

engine/
    __init__.py
    context.py           # EngineContext: ruleset + world + rng + clock (DI-контейнер)
    character.py         # CharacterState: нормализация, клампы, деривация
    checks.py            # реестр стратегий проверок (d20 / dice_pool / percentile)
    combat.py            # реестр стратегий боя (заменяет if/elif в run_round)
    progression.py       # повышение/накопление по декларативным требованиям
    resources.py         # ресурсы: min/max/regen/spend, хуки on_rest/on_turn
    abilities.py         # каталог способностей, стоимость, кулдаун, эффекты
    effects.py           # состояния/баффы/дебаффы/недостатки
    inventory.py         # предметы, стеки, экипировка, категории
    memory.py            # трёхслойная память кампании (summary/clues/consequences)
    campaign.py          # сессия, арка, версия правил, снапшот
```

### 4.3 Схема Ruleset (данные, а не код)

```python
@dataclass(frozen=True)
class Ruleset:
    id: str                      # "lotm", "cultivation_demo"
    version: str                 # "1.0.0" — пишется в кампанию
    character: CharacterSchema
    progression: Progression
    resources: list[ResourceDef]
    abilities: AbilityCatalog
    conditions: dict[str, ConditionDef]
    checks: CheckConfig
    combat: CombatConfig
    narrative: NarrativeConfig   # стиль Мастера, ограничения, тон
    lore_ref: str                # "worlds.lotm_pack" — ссылка, не копия

@dataclass(frozen=True)
class CharacterSchema:
    stats: dict[str, StatDef]     # {"str": {min:8, max:20, default:10, mod:"d20"}, ...}
    derived: dict[str, DerivedDef]# {"ac": "10 + mod(dex)", "max_hp": "hp_factor * ..."}
    extras: list[ExtraDef]        # произвольные поля (pathway, sequence, sphere...)

@dataclass(frozen=True)
class Progression:
    track: list[TrackStep]        # [TrackStep(id="9", order=1, title="Провидец", unlock={...}), ...]
    ascending: bool               # False для LOTM (0 — выше), True для LitRPG
    accumulate: AccumulateDef     # {"resource": "digestion", "from": ["acting_gain"], "scale": "seq"}
    requirements: list[Requirement]  # [{"resource":"digestion","op":">=","value":100}, ...]
    on_advance: dict              # {"reset": ["digestion"], "refill": ["sanity","spell_slots"]}
    grants: list[GrantDef]        # черты/способности/слоты по ступеням

@dataclass(frozen=True)
class ResourceDef:
    key: str; label: str
    min: int; max: int | str      # str = выражение от ступени
    regen: RegenDef               # {"on_rest": "full", "per_turn": 0}
    on_zero: str | None           # "gray_fog" | "death" | "corruption_check"
```

**Правило безопасности (требование ТЗ):** `Ruleset` — **только данные**. Никакого `exec`/`eval`/`importlib` по имени файла из пользовательского пака. Все сложные механики — **именованные обработчики ядра** из белого списка:

```python
EFFECT_HANDLERS = {"damage": ..., "heal": ..., "apply_condition": ...,
                   "gray_fog_save": ..., "advance_track": ..., "spend_resource": ...}
CHECK_STRATEGIES = {"d20": ..., "dice_pool": ..., "percentile": ...}
COMBAT_KINDS = {"attack": ..., "ability": ..., "stunt": ..., "special": ...}
```

Пак выбирает механизм **по имени из реестра** и задаёт параметры. Неизвестное имя → `RulesetValidationError` на старте, а не 500 в бою.

### 4.4 Как это стыкуется с существующим кодом (минимальные швы)

| Шов | Сейчас | После |
|---|---|---|
| `rules.py` | импортирует `lotm_data` напрямую | `rules.py` получает `ctx.ruleset` (по умолчанию = `LegacyLotmAdapter`) |
| `combat_engine.run_round` | `if kind == "cantrip" ... elif` | `COMBAT_KINDS[ruleset.combat.kinds[kind]](...)` |
| `_finish_victory` (+digestion) | хардкод | `ruleset.progression.accumulate` + хук `on_victory` |
| `_gray_fog_save` | хардкод | `resources["sanity"].on_zero == "gray_fog"` |
| `_scaled_digestion_gain` | хардкод в `h_story` | `progression.accumulate.scale` |
| `h_promote._apply_promote` | хардкод последовательностей | `engine.progression.advance()` |
| `db` | 9 LOTM-колонок | + `world_id`, `ruleset_id`, `ruleset_version`, `state_json` |

---

## 5. Два примера на одной архитектуре

### 5.1 Пример A — LOTM (через адаптер, поведение 1:1)

```python
# rulesets/builtin/lotm.py
from rulesets.adapters.legacy_worldpack import from_worldpack

LOTM = from_worldpack(
    world="lotm",
    version="1.0.0",
    progression={
        "track": [{"id": str(s), "order": 10 - s, "title_ref": f"SEQUENCE_TITLES.{p}" } for s in (9,8,7,6,5,4,3,2,1,0)],
        "ascending": False,                      # 9 → 0 = рост
        "accumulate": {"resource": "digestion", "from_field": "acting_gain",
                       "scale": "lotm_scaled_gain"},   # ссылка на существующую функцию
        "requirements": [{"resource": "digestion", "op": ">=", "value": 100}],
        "on_advance": {"reset": ["digestion"], "refill": ["sanity", "spell_slots"]},
    },
    resources=[
        {"key": "sanity", "min": 5, "max": 100, "regen": {"on_rest": "full"},
         "on_zero": "insanity"},
        {"key": "spirit_slots", "min": 0, "max": "spell_slots_for",
         "regen": {"on_rest": "full"}},
        {"key": "path_res", "min": 0, "max": "PATHWAY_MECHANICS.max_base",
         "regen": {"on_combat_start": "reset"}},
    ],
)
```

**Ожидаемый результат:** `test_rules.py` (33), `test_combat_engine.py` (16), `test_world_packs.py` — зелёные без правок. `digestion` растёт теми же шагами, Серый Туман срабатывает при `hp ≤ 0`, `/promote` требует 100%.

### 5.2 Пример B — культивационная RPG (только как декларация)

```python
CULTIVATION_DEMO = Ruleset(
    id="cultivation_demo", version="0.1.0",
    character=CharacterSchema(
        stats={"body": {"min": 1, "max": 100, "default": 5},
               "spirit": {"min": 1, "max": 100, "default": 5}},
        derived={"max_qi": "spirit * 10 + sphere_index * 50",
                 "defense": "body // 10"},
    ),
    progression=Progression(
        track=[  # ВОЗРАСТАЮЩАЯ шкала — противоположность LOTM
            {"id": "body_tempering",  "order": 1, "title": "Закалка тела"},
            {"id": "qi_condensation", "order": 2, "title": "Сгущение ци"},
            {"id": "foundation",      "order": 3, "title": "Основа"},
            {"id": "core",            "order": 4, "title": "Ядро"},
            {"id": "nascent_soul",    "order": 5, "title": "Душа-младенец"},
        ],
        ascending=True,
        accumulate={"resource": "qi", "from_field": "cultivation_gain"},
        requirements=[
            {"resource": "qi", "op": ">=", "value": "breakthrough_threshold"},
            {"karma", "op": "<=", "value": 40},          # карма — блокирующее условие
        ],
        on_advance={"reset": [], "refill": ["qi"],
                    "effects": [{"handler": "apply_condition",
                                 "args": {"id": "qi_deviation", "duration": 3}}]},
    ),
    resources=[
        {"key": "qi",   "min": 0, "max": "max_qi", "regen": {"per_day": "spirit * 2"}},
        {"key": "karma","min": 0, "max": 100,      "on_max": "tribulation"},
    ],
    checks=CheckConfig(kind="dice_pool",     # не D20: пул d10, успех на 7+
                       config={"pool": "body // 10 + 1", "sides": 10, "threshold": 7}),
    combat=CombatConfig(kinds=["attack", "technique", "defense"], damage_types=["physical", "spiritual"]),
    narrative=NarrativeConfig(style="xiuxian_ascetic", constraints=["никакой техники выше сферы"]),
    lore_ref="worlds.cultivation_demo_pack",
)
```

**Что доказывает пара:** движок не знает ни про 22 пути, ни про сферы. Он знает про `track` + `requirements` + `accumulate` + `resources[].on_zero`. `ascending` и `checks.kind` — единственные переключатели, которые реально меняют физику.

---

## 6. Совместимость с LOTM и существующей БД

### 6.1 Что обязано выжить (проверено по факту)

| Объект | Кол-во в локальной БД | Где живёт | Риск |
|---|---:|---|---|
| Аккаунты / персонажи | **4** строки `characters` (37 колонок) | `characters` | сохранить целиком |
| Сюжетные сессии | **26** строк `story_sessions` (22 колонки) | `story_sessions` | сохранить целиком |
| Summary / clues / consequences | JSON в `story_sessions` | `summary`, `clues_json`, `consequences_json`, `npcs_json` | **уже универсальны** |
| Переваривание, рассудок, слоты, черты | колонки | `characters` | остаются на месте |
| Артефакты, инвентарь | JSON | `characters.artifacts/inventory` | остаются |
| Экономика | `story_sessions.turns_left`, `payments_log` | — | не трогаем |

### 6.2 Принципиальная позиция: **аддитивная миграция, ноль переименований**

`db._migrate_columns()` уже реализует безопасный механизм: `PRAGMA table_info` → `ALTER TABLE ADD COLUMN` только для отсутствующих. **Никаких `RENAME`, `DROP`, `UPDATE` существующих значений.** Это единственный допустимый путь.

Предлагаемые новые колонки (все `NOT NULL DEFAULT`, кроме nullable `state_json`):

| Таблица | Колонка | Тип | Default | Смысл |
|---|---|---|---|---|
| `characters` | `world_id` | TEXT | `''` | `''` → legacy, читается как `world_pack` кампании |
| `characters` | `ruleset_id` | TEXT | `''` | `''` → `'lotm'` через адаптер |
| `characters` | `ruleset_version` | TEXT | `''` | `''` → `'1.0.0'` |
| `characters` | `state_json` | TEXT **NULL** | `NULL` | универсальный контейнер: `{resources:{}, track:{}, abilities:[], effects:[]}` |
| `story_sessions` | `world_id` | TEXT | `''` | мир кампании |
| `story_sessions` | `ruleset_id` | TEXT | `''` | правила кампании |
| `story_sessions` | `ruleset_version` | TEXT | `''` | **версия-замок**: апдейт ruleset не ломает идущую историю |
| `story_sessions` | `state_json` | TEXT **NULL** | `NULL` | снапшот состояния правил (валидируется при загрузке) |

**Мост обратной совместимости (слой legacy-чтения):**

```python
# engine/campaign.py — читает ЛЮБУЮ кампанию, старую и новую
def load_campaign(char: dict, session: dict) -> CampaignState:
    world = char.get("world_id") or session.get("world_id") or config.WORLD_PACK
    rid   = char.get("ruleset_id") or session.get("ruleset_id") or "lotm"
    ver   = session.get("ruleset_version") or "1.0.0"
    rs    = load_ruleset(rid, ver)           # точная версия, не «последняя»
    if char.get("ruleset_id") == "" and rid == "lotm":
        return LegacyLotmAdapter(rs).hydrate(char, session)   # 9 колонок → state_json
    return HydratedState(rs, char, session)
```

**Гарантия:** для старых записей (`world_id=''`) `LegacyLotmAdapter` собирает `state_json` **на лету** из `pathway/sequence/digestion/sanity/spell_slots/lair_uses/pathway_choices/feats` и не пишет в БД, пока игрок не совершит следующий ход. Первый ход — материализует снапшот. До этого момента **байты в БД не изменены**.

### 6.3 Версионирование правил

- `ruleset_version` **копируется в кампанию при создании** и больше не меняется.
- `load_ruleset(id, version)` ищет точное совпадение; нет — берёт ближайшую совместимую (`major` совпадает) и логирует `WARN`, но **не падает**.
- Пак пользователя может объявить `min_engine_version`; если ядро старше — отказ на загрузке, а не в середине боя.
- Миграция данных кампании между версиями ruleset — **только явным скриптом**, никогда автоматически в рантайме.

### 6.4 Мир как атрибут кампании, а не сервера

**Сейчас:** `config.WORLD_PACK` — глобальная переменная процесса. Один сервер = один мир.
**Целевое:** `world_id` определяется кампанией; `config.WORLD_PACK` остаётся **дефолтом для новых кампаний**. Это позволяет LOTM и второму миру жить на одном VPS без второго деплоя — и не ломает текущий прод (у всех старых записей `world_id=''` → `config.WORLD_PACK`).

---

## 7. Список рисков

### 7.1 Архитектурные

| # | Риск | Вероятность | Удар | Митигация |
|---|---|---|---|---|
| R1 | `test_world_packs.check_math_parity` блокирует любой мир с иной математикой | **высокая** | блокирующий | Не удалять тест: разделить на `test_pack_parity` (для legacy-миров) и `test_ruleset_contract` (для новых) |
| R2 | `lotm_data` — глобальный реэкспорт через `globals().update`; 24 модуля держат статический импорт. Ленивый/параметрический пак сломает их | высокая | высокий | Не менять `lotm_data`. Ruleset-слой живёт **рядом**, читая `lotm_data` как есть |
| R3 | `h_story.py` 1711 строк, промпт строится из 12+ источников лора. Второй мир потребует второго промпта | высокая | высокий | Вынести сборку промпта в `engine/narrative.py` как шаблонизатор с секциями из `NarrativeConfig` |
| R4 | Канон живёт **в тексте промпта** (S8, S9), а не в данных. Автор мира не сможет его заменить | средняя | средний | `NarrativeConfig.system_prompt_ref` + `prompt_sections` в Ruleset |
| R5 | `static/index.html` содержит полную копию лора (S12) — второй источник правды разъедется | **высокая** | средний | DemoApi должен брать данные из снапшота `/api/meta`, а хардкод — только как fallback и с пометкой «демо» |

### 7.2 Функциональные

| # | Риск | Митигация |
|---|---|---|
| R6 | Перенос `_scaled_digestion_gain` в `progression` изменит темп прогресса игроков | Сравнительный тест: 10 000 случайных входов, старая и новая функция → идентичный вывод |
| R7 | `db.update_character` пишет плоские поля; `state_json` создаст двойную запись → рассинхрон | Source-of-truth: legacy-колонки **главные** для LOTM, `state_json` — только для новых миров; для LOTM `state_json` nullable и не читается |
| R8 | `h_promote` меняет `pathway` при seq=5 (Колесо Фортуны) — уникальная механика LOTM | В Ruleset: `requirements` + `transitions` (разрешённые смены пути на ступенях) |
| R9 | `h_perks.reset_combat_uses` и `lair_uses` — счётчики «раз за бой», привязанные к `PATHWAY_MECHANICS` | Вынести в `engine/resources.py` как `ResourceDef(regen={on_combat_start:"reset"})` |
| R10 | Вебхук Lava/HMAC и экономика ходов завязаны на `story_sessions` | Не трогаем вообще: экономика не зависит от правил |

### 7.3 Обнаруженные дефекты текущего состояния (не связаны с универсализацией)

| # | Дефект | Где | Комментарий |
|---|---|---|---|
| **D1** | Осиротевшая колонка `characters.tp` | `db.py` (PRAGMA показал `tp`) | Нет в `SCHEMA`, нет в `_CHAR_EXTRA_COLUMNS`, нет в `EDITABLE`, нет в `_decode`. Не читается и не пишется. Артефакт ручного изменения БД. **Трогать не нужно**, но зафиксировать. |
| **D2** | `race`, `faction`, `char_class`, `level` — наследие D&D-эпохи | `characters` | `race`/`faction` пустые; `char_class` = «Путь — Ступень»; `level` = `OPEN_TIERS[seq]`. Работают как кэш, но смысл перегружен |
| **D3** | `rules.BLOOD_FACTIONS = set()` — мёртвый код | `rules.py:560`, используется в `h_combat:512` | Всегда False, ветка недостижима |
| **D4** | `rules.SKILL_ALIASES = {}` — пустой | `rules.py:195` | Пустая индirection |
| **D5** | `lotm_paths_{a,b,c,d}.py` имеют 0 вхождений ключевых слов лора grep-ом — потому что это чистые dict-данные; **используются** через `worlds/lotm_pack.py:245-248` | — | Не мёртвый код (проверено импортом) |
| **D6** | Python 3.14 (системный) **без pytest**; все тесты — `unittest`, запуск только `python test_*.py` | окружение | Зафиксировать: `pytest` в `requirements.txt` отсутствует. CI-прогон должен использовать `python -m unittest` |

---

## 8. Оценка сложности внедрения

| Этап | Работа | Сложность | Миграция БД | Риск для прода | Срок (оценка) |
|---|---|---|---|---|---|
| **E0** | Заморозка контракта: `test_world_packs` разделить на parity/contract, добавить golden-тесты `_scaled_digestion_gain`, `_finish_victory`, `_gray_fog_save` | S | нет | нет | 0.5 дня |
| **E1** | `rulesets/schema.py` + `validators.py` + `adapters/legacy_worldpack.py` (**чистый код, ничего не подключено**) | M | нет | нулевой (не вызывается) | 2 дня |
| **E2** | `rulesets/builtin/lotm.py` — адаптер над `worlds.lotm_pack`; тест: `LegacyLotmAdapter` даёт те же значения, что текущий код на 10k фикстур | M | нет | нулевой | 2 дня |
| **E3** | `engine/progression.py` + переключение `h_promote._apply_promote` за флагом `FEATURE_RULESET=1` | **L** | нет | **средний** (промоушен — ядро игры) | 3 дня |
| **E4** | `engine/resources.py` + `_finish_victory` / `_gray_fog_save` / `_scaled_digestion_gain` за флагом | L | нет | **высокий** (баланс прогресса) | 3 дня |
| **E5** | Колонки `world_id/ruleset_id/ruleset_version/state_json` + `LegacyLotmAdapter.hydrate` | M | **да, аддитивная** | низкий (старые читаются как есть) | 1.5 дня |
| **E6** | `engine/checks.py` + `engine/combat.py` — реестры стратегий, `run_round` через `COMBAT_KINDS` | **L** | нет | высокий | 4 дня |
| **E7** | `engine/narrative.py` — вынести сборку промпта из `h_story._call_ai_gm` | **L** | нет | средний (качество ИИ) | 4 дня |
| **E8** | Второй Ruleset (культивация) как **proof of concept** на стенде, не в проде | M | нет | нулевой | 3 дня |
| **E9** | Клиент: DemoApi и `FALLBACK_META` → снапшот из `/api/meta` | M | нет | низкий | 2 дня |

**Итого:** ~22.5 дня, из них **первые 7.5 дней не касаются прода вообще** (E0-E2 — новый код, не вызываемый).

### 8.1 Где НЕ нужна миграция БД

- E0-E4, E6-E9 — вся логика работает на существующих 37 колонках.
- Единственная миграция — **E5**, и она **аддитивная** (`ALTER TABLE ADD COLUMN` с `DEFAULT`), уже поддержана `_migrate_columns()` и идемпотентна при каждом старте.

### 8.2 Что лучше оставить в текущих файлах

| Модуль | Почему не трогать |
|---|---|
| `db.py` (экономическая часть: `try_consume_turn`, `payments_log`, `player_logins`) | проверено 13+7 тестами, любое движение = риск денег |
| `h_shop.py`, `web_app.py:/api/webhook/lava` | HMAC, fail-closed, VIP-пулы — трогать запрещено |
| `h_dice.py`, `h_encounter.py` | уже универсальны, вынос = чистые потери |
| `lotm_paths_{a,b,c,d}.py`, `lotm_restrictions.py` | чистые данные, вынос ничего не даст |
| `ui.py` | зависит от `rules.ABILITIES/SKILLS`, но структурно нейтрален |

### 8.3 Что выделить в первую очередь (порядок)

1. **`rulesets/schema.py`** — без него нечего обсуждать. Чистые dataclass-ы, ноль зависимостей.
2. **`adapters/legacy_worldpack.py`** — доказывает, что LOTM выражается декларативно, без изменения поведения.
3. **`engine/progression.py`** — самая востребованная вариативная механика (шкалы, условия, прорывы).
4. **`engine/resources.py`** — второй по востребованности (мана/ци/карма/коррупция).
5. **`engine/narrative.py`** — снимает главный блокер для авторских миров (промпт).

---

## 9. Пошаговый план миграции

### Шаг 0 — Фиксация базовой линии (сегодня, 0 риска)
1. `git tag audit-baseline-a8eb545` — точка отката.
2. Записать: 17/17 модулей импортируются; 69/69 тестов зелёные (13 economy + 7 payments + 33 rules + 16 combat); `test_world_packs` — PASS на обоих паках.
3. Снять read-only дамп схемы: `PRAGMA table_info` (37 + 22 колонки) в `docs/schema_baseline.txt`.

### Шаг 1 — Слой правил, не подключённый к продакшену
4. `rulesets/schema.py`: `Ruleset`, `CharacterSchema`, `Progression`, `ResourceDef`, `AbilityCatalog`, `CombatConfig`, `CheckConfig`, `NarrativeConfig`.
5. `rulesets/validators.py`: проверка ссылок на обработчики из белого списка; отказ при неизвестном имени.
6. `rulesets/builtin/lotm.py` + `adapters/legacy_worldpack.py`.
7. Тест `test_ruleset_lotm.py`: `LegacyLotmAdapter.max_hp(path, seq, feats, choices)` == `rules.sequence_max_hp(...)` на всех 25 путях × 10 ступенях × 3 наборах черт.

### Шаг 2 — Прогрессия за флагом
8. `engine/progression.py`: `advance()`, `accumulate()`, `check_requirements()`.
9. `h_promote._apply_promote` → `if config.FEATURE_RULESET: engine.progression.advance(...) else: <старый код>`.
10. Golden-тест: 500 прогонов `_apply_promote` старым и новым путём → идентичные `db.update_character`-аргументы.

### Шаг 3 — Ресурсы за флагом
11. `engine/resources.py`: `spend`, `regen`, `on_zero`.
12. Заменить `_finish_victory`(+digestion), `_gray_fog_save`(sanity −15), `_scaled_digestion_gain` на явные хендлеры за флагом.
13. Тест-паритет: 10 000 случайных `(seq, raw_gain, success)` → идентичный вывод.

### Шаг 4 — БД: аддитивные колонки
14. Добавить 4 колонки в `characters` и 4 в `story_sessions` в `_CHAR_EXTRA_COLUMNS` / `_STORY_EXTRA_COLUMNS`.
15. `LegacyLotmAdapter.hydrate()` — чтение старых записей без записи.
16. Тест: поднять **копию** `data/bot.db` → прочитать все 4 персонажа и 26 сессий → значения совпадают поле-в-поле с baseline.

### Шаг 5 — Проверки и бой
17. `engine/checks.py`, `engine/combat.py`: реестры `CHECK_STRATEGIES` / `COMBAT_KINDS`.
18. `run_round` переписать на диспетчеризацию **с сохранением сигнатуры** (313 строк → каркас + стратегии).
19. Регресс: `test_combat_engine.py` (16) + 500 рандомных раундов old-vs-new.

### Шаг 6 — Нарратив
20. `engine/narrative.py`: шаблон промпта с секциями (`system`, `world`, `character`, `memory`, `turn`).
21. `_call_ai_gm` → `engine.narrative.build_prompt(...)`. Сравнение промптов: диф по 20 реальным сценам должен быть пустым для LOTM.

### Шаг 7 — Proof of concept второго мира
22. `rulesets/builtin/cultivation.py` — только на стенде.
23. Прогон: создание персонажа → 20 ходов → прорыв сферы → проверить, что LOTM-код не вызывается.

### Шаг 8 — Клиент
24. `DemoApi.PATHS` → `/api/meta` снапшот; хардкод оставить только как fallback.

### Шаг 9 — Выпуск
25. `FEATURE_RULESET=1` в `.env` прода после 7 дней зелёного канареечного теста на копии БД.
26. Тег `ruleset-v1.0`, обновление `.project_memory.json`.

---

## 10. Обязательные регрессионные тесты

### 10.1 Существующие (baseline — все зелёные, не ломать)

| Файл | Кол-во | Что покрывает | Статус |
|---|---:|---|---|
| `test_economy.py` | 13 | VIP-пулы, TOCTOU, «Дело дня», реф-антифарм, откат при сбое ИИ | ✅ OK |
| `test_payments.py` | 7 | Telegram Stars, HMAC Lava, идемпотентность | ✅ OK |
| `test_rules.py` | 33 | кубы, проверки, HP, инвентарь | ✅ OK |
| `test_combat_engine.py` | 16 | раунд, умения, трюк, Серый Туман, digestion за победу | ✅ OK |
| `test_world_packs.py` | (script) | контракт 30 атрибутов + 16 функций + паритет математики + прокси | ✅ PASS |

### 10.2 Новые тесты (обязательные перед включением флага)

| # | Тест | Что проверяет | Критерий |
|---|---|---|---|
| **T1** | `test_ruleset_lotm_parity.py` | `LegacyLotmAdapter` == текущие функции | 25 путей × 10 ступеней × 3 набора черт × 4 варианта веток — **бит-в-бит** |
| **T2** | `test_migration_readonly.py` | Копия `data/bot.db`: чтение 4 персонажей + 26 сессий через новое ядро | Идентичность всех 37/22 полей; `mtime` БД не изменён |
| **T3** | `test_digestion_golden.py` | `_scaled_digestion_gain` old vs new | 10 000 случайных входов → 0 расхождений |
| **T4** | `test_promote_golden.py` | `_apply_promote` old vs new | 500 сценариев → идентичные аргументы `update_character` |
| **T5** | `test_combat_round_parity.py` | `run_round` old vs new (с фиксированным seed) | 500 раундов, все 5 `kind`, идентичные `CombatOutcome` |
| **T6** | `test_prompt_diff.py` | Промпт LOTM до/после `engine/narrative` | Диф пустой на 20 реальных сценах |
| **T7** | `test_ruleset_sandbox.py` | Ruleset не может исполнить чужой код | Пак с `handler="__import__('os')"` → `RulesetValidationError` на загрузке |
| **T8** | `test_campaign_version_lock.py` | Кампания держит `ruleset_version` | Обновление ruleset 1.0→1.1 не меняет чтение кампании 1.0 |
| **T9** | `test_legacy_null_world.py` | Записи с `world_id=''` | Читаются как LOTM, `state_json` не пишется до первого хода |
| **T10** | `test_economy_untouched.py` | Регресс экономики после E5 | 13 тестов `test_economy` + 7 `test_payments` — без изменений |
| **T11** | `test_second_world_standalone.py` | Cultivation PoC | Персонаж создаётся, 20 ходов, прорыв сферы; **ноль** вызовов `lotm_data` в трейсе |

---

## 11. Краткий отчёт

### Что сейчас **реально реализовано** (проверено кодом)

- Полноценная D20-RPG: point-buy, навыки, экспертиза, преимущество/помеха, кубы-парсер, инициатива, ОЗ/временные HP, 15 состояний.
- Боевой движок на 5 видов действий (`cantrip/mech/myth/sk/stunt`), контратака, помеха от трюка, спасение от смерти.
- LOTM-слой: 24 пути-ключа (включая 2 алиаса), 10 ступеней 9→0, 3 ветки на ступень, 6 предысторий, 6 регионов, календарь мировых событий, запечатанные артефакты с проклятиями.
- Прогрессия: переваривание зелий (0–100%), ритуал повышения, сброс ресурсов, выдача черт, смена пути на ступени 5.
- ИИ-Мастер: единый вызов LLM, JSON-протокол на 14 полей, трёхслойная память (summary ≤800/1600 VIP, clues ≤12, consequences ≤8 со структурой `{target, event, threat, trigger}`), fallback без ключа.
- Экономика: ходы, VIP/VIP+, «Дело дня», реф-система с анти-фармом, Telegram Stars, Lava с HMAC, глобальный суточный кап, атомарное списание (TOCTOU-защита).
- Веб-платформа: 14 эндпоинтов, initData-авторизация, SPA на 3346 строк с оффлайн-демо.
- **Слой лора `worlds/`** с двумя паками и прокси-выбором через `.env`.
- 69 автотестов.

### Что пока **только планируется** (и чего нет в коде)

- Слой **Rules** как данные: схемы персонажа, прогрессии, ресурсов, способностей, условий — отсутствует.
- Диспетчеризация проверок/боя через реестры стратегий — отсутствует (жёсткие `if/elif`).
- Хранение `world_id/ruleset_id/ruleset_version/state_json` — отсутствует.
- Версионирование правил и версия-замок кампании — отсутствует.
- Литеральные «Config-паки» от сторонних авторов — отсутствует (и по ТЗ не должно исполнять код).
- Рецепты зелий как механика — **нет даже в LOTM**, только текст в промпте.
- Мультимир на одном инстансе — невозможно (глобальный `config.WORLD_PACK`).

### Какие зависимости от LOTM **обнаружены**

- **Прямые:** 9 из 37 колонок `characters`; 30 атрибутов + 16 функций контракта пака; 50 обращений `lotm.*` в `web_app`; 37 в `h_story`; 49 к `pathway` в `h_build`.
- **Скрытые (16 штук, S1-S16):** дефолт `location='Тинген...'` в DDL, лор в описаниях навыков и стартовом инвентаре, `+digestion` в `_finish_victory`, Серый Туман в `_gray_fog_save`, формула переваривания в `_scaled_digestion_gain`, канон-маркеры в классификаторе риска, канон в тексте системного промпта, UI-строки «Когитация/Ячейки духовности», `lotm_restrictions.ONCE_PER_BATTLE`, полная копия лора в `DemoApi.PATHS` (index.html), спец-кейс `pathway==='error'` в JS, `START_SEQUENCE=9`, требование паритета математики в тесте.

### Что можно **безопасно вынести** (без миграции БД и без риска для прода)

1. Броски кубов и парсер выражений — `h_dice`, `rules.roll_expression` (уже универсальны).
2. Урон/лечение/состояния — чистые функции.
3. Трёхслойная память — `story_sessions` уже универсальна по форме.
4. Экономика — изолирована от правил полностью.
5. Каталог артефактов как «форма» (шасси + проклятие) — формат универсален.
6. Реестр паков `worlds/__init__.py` — станет подмножеством реестра `rulesets`.
7. Каркас боевого раунда — при диспетчеризации сохраняется сигнатура.

### С чего **следует начинать** рефакторинг

**Начинать не с кода, а с фиксации инвариантов.** Три шага, каждый — 0.5–2 дня и **ноль** влияния на прод:

1. **E0 (0.5 дня):** тег `audit-baseline-a8eb545`, read-only дамп схемы (37 + 22 колонки), разделение `test_world_packs` на `parity` (legacy) и `contract` (новые миры) — снять замок R1.
2. **E1 (2 дня):** `rulesets/schema.py` + `validators.py` — чистые dataclass-ы, не подключённые ни к одному хендлеру. Здесь же — белый список обработчиков (требование безопасности из ТЗ).
3. **E2 (2 дня):** `adapters/legacy_worldpack.py` + `rulesets/builtin/lotm.py` + тест **T1** — доказательство, что LOTM выражается декларативно и бит-в-бит совпадает с текущим поведением.

Только после зелёного **T1** имеет смысл касаться `h_promote` (E3) и `combat_engine` (E4) — и всегда за флагом `FEATURE_RULESET`, с golden-тестами T3/T4/T5.

**LOTM не переписывается никогда.** Он остаётся на `worlds/lotm_pack.py` и `lotm_data.py`; Ruleset-слой читает его через адаптер. Универсализация достигается **параллельным** слоем, а не заменой работающего продукта.

---

## Приложение. Состояние Git и окружения (baseline)

```
branch: master
HEAD:   a8eb545 «UI: финальная полировка интерфейса перед деплоем (static/index.html)»
status: чисто, кроме  _backups/index_pre_ui_polish_2026-11.html (untracked, бэкап)

Импорт модулей: 17/17 OK (config, lotm_data, rules, combat_engine, db, ui, h_perks,
                h_story, h_combat, h_dice, h_encounter, h_shop, h_profile, h_build,
                h_promote, h_abilities, web_app)
WORLD_PACK:     lotm (WORLD_META.key=lotm, путей: 25, SEQUENCES: [9..0])
Тесты:          69/69 PASS (13 + 7 + 33 + 16) + test_world_packs PASS на обоих паках
Локальная БД:   data/bot.db 229 376 B — characters: 4 строки / 37 колонок
                                        story_sessions: 26 строк / 22 колонки
Python:         3.14 (системный), pytest ОТСУТСТВУЕТ — тесты запускаются `python test_*.py`
Секреты:        .env НЕ читался; изменений в конфигурации production нет
```

**Дефекты baseline (не связаны с универсализацией, зафиксированы отдельно):** D1 осиротевшая колонка `characters.tp`; D2 наследие `race`/`faction`/`char_class`/`level`; D3 мёртвый `BLOOD_FACTIONS`; D4 пустой `SKILL_ALIASES`; D6 отсутствие pytest.
