# WORLD ENGINE ARCHITECTURE — целевая архитектура Universal RPG Engine

**Дата:** 30.11.2026 · **Статус:** проект (не реализовано) · **Связанный документ:** `WORLD_ENGINE_AUDIT.md`

---

## 1. Принципы (которые нельзя нарушить)

| # | Принцип | Следствие |
|---|---|---|
| **P1** | **LOTM не переписывается.** Он работает на `worlds/lotm_pack.py` + `lotm_data.py` сквозь адаптер. | Ни одна строка `lotm_paths_*.py` не удаляется. Тест `test_world_packs` остаётся зелёным. |
| **P2** | **Ruleset — это данные, не код.** Пак выбирает механизм по имени из белого списка и задаёт параметры. | `exec`/`eval`/динамический `import` по имени из пака — **запрещены**. Неизвестный обработчик → отказ на загрузке, а не 500 в бою. |
| **P3** | **Аддитивность.** Новые колонки — `ALTER TABLE ADD COLUMN` с `DEFAULT`. Никаких `RENAME`/`DROP`. | Существующие 37 + 22 колонки остаются нетронутыми навсегда. |
| **P4** | **Обратная совместимость по умолчанию.** Пустой `ruleset_id` = LOTM legacy. | 4 персонажа и 26 сессий читаются без изменений, `mtime` БД не меняется. |
| **P5** | **Версия-замок.** Кампания помнит `ruleset_version`. | Обновление правил не ломает начатую историю. |
| **P6** | **Один шов — один флаг.** Любая замена логики в существующих файлах идёт под `FEATURE_RULESET`. | Откат = `.env`, а не `git revert`. |
| **P7** | **Разделение «когда»/«что».** Ядро знает *когда* вызывать; Ruleset знает *что* делать. | `if/elif` по именам миров запрещены. |

---

## 2. Общая схема слоёв

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                        ПРЕДСТАВЛЕНИЕ (не меняется)                            │
│   aiogram-хендлеры: h_build h_promote h_abilities h_combat h_story h_shop ... │
│   FastAPI: web_app.py (14 эндпоинтов) ──► static/index.html (SPA)            │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │  вызовы движка
┌──────────────────────────────▼───────────────────────────────────────────────┐
│                    ENGINE — универсальное ядро (НОВОЕ)                        │
│                                                                               │
│  context.py     EngineContext(ruleset, world, rng, clock, uid)                │
│  character.py   CharacterState: деривация, клампы, валидация                  │
│  checks.py      CHECK_STRATEGIES: d20 | dice_pool | percentile | threshold    │
│  combat.py      COMBAT_KINDS: attack | ability | stunt | special              │
│  progression.py advance() accumulate() check_requirements()                   │
│  resources.py   spend() regen() on_zero()  ── хуки on_rest/on_turn/on_combat  │
│  abilities.py   каталог: cost, cooldown, effect-handler, once_per_battle      │
│  effects.py     CONDITIONS/баффы/дебаффы/недостатки + длительность            │
│  inventory.py   предметы, стеки, экипировка, категории                        │
│  memory.py      summary / clues / consequences / npcs / history               │
│  campaign.py    сессия + world_id + ruleset_version + снапшот                 │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │  читает правила
┌──────────────────────────────▼───────────────────────────────────────────────┐
│                  RULESETS — декларативные наборы правил (НОВОЕ)               │
│                                                                               │
│  schema.py      dataclass-схемы + валидация типов                             │
│  validators.py  белый список обработчиков, ссылочная целостность             │
│  loader.py      load_ruleset(id, version) — реестр + кэш + версии             │
│  builtin/lotm.py        → adapters/legacy_worldpack.py → worlds/lotm_pack     │
│  builtin/cultivation.py → только стенд, PoC                                   │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │  читает лор
┌──────────────────────────────▼───────────────────────────────────────────────┐
│                   LORE — слой миров (СУЩЕСТВУЕТ, не трогаем)                  │
│  worlds/__init__.py   PACKS = {"lotm", "original"}  load_pack(WORLD_PACK)     │
│  worlds/lotm_pack.py  математика + 22 пути + 6 предысторий + 6 регионов       │
│  worlds/original_pack.py                                                      │
│  lotm_data.py         прозрачный прокси (24 модуля держат static import)      │
│  lotm_paths_a..d.py   канон способностей (1291 стр. данных)                   │
│  lotm_restrictions.py ONCE_PER_BATTLE / SUMMON_KEYS                            │
└──────────────────────────────┬───────────────────────────────────────────────┘
                               │  persistence
┌──────────────────────────────▼───────────────────────────────────────────────┐
│                         DATA — SQLite (аддитивно)                             │
│  characters      37 колонок + world_id, ruleset_id, ruleset_version, state_json│
│  story_sessions  22 колонки + те же 4                                         │
│  roll_log · combat · initiative · dm_registry · payments_log · ...            │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Ключевая инверсия:** сегодня стрелка идёт `rules.py → lotm_data` статически. Завтра — `engine → ruleset → те же данные`, но **через параметр** (`ctx.ruleset`), а не через глобальный импорт. `rules.py` и `lotm_data.py` при этом не удаляются: первый остаётся реализацией D20-стратегий, второй — источником лора LOTM.

---

## 3. Схемы данных Ruleset

### 3.1 Корень

```python
# rulesets/schema.py
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Ruleset:
    id: str                       # "lotm"
    version: str                  # "1.0.0"  → копируется в кампанию
    min_engine_version: str       # "1.0.0"  → отказ при старом ядре
    character:  CharacterSchema
    progression: Progression
    resources:  tuple[ResourceDef, ...]
    abilities:  AbilityCatalog
    conditions: dict[str, ConditionDef]
    checks:     CheckConfig
    combat:     CombatConfig
    narrative:  NarrativeConfig
    lore_ref:   str | None        # "worlds.lotm_pack" — ССЫЛКА, не копия
```

### 3.2 CharacterSchema

```python
@dataclass(frozen=True)
class StatDef:
    key: str; label: str
    min: int = 1; max: int = 20; default: int = 10
    mod: str = "d20"                    # "d20" | "linear" | None

@dataclass(frozen=True)
class DerivedDef:
    key: str                            # "ac" | "max_hp" | "max_qi"
    expr: str                           # БЕЗОПАСНОЕ выражение из белого списка операторов
    # expr: "10 + mod(dex)" | "hp_factor(seq) + 2 * con_mod"

@dataclass(frozen=True)
class ExtraDef:                         # произвольные поля персонажа
    key: str                            # "pathway" | "sphere" | "class"
    type: str                           # "str" | "int" | "enum" | "json"
    values: tuple[str, ...] = ()        # для enum
    default: object = None

@dataclass(frozen=True)
class CharacterSchema:
    stats:    dict[str, StatDef]
    derived:  dict[str, DerivedDef]
    extras:   tuple[ExtraDef, ...] = ()
    flaws:    tuple[FlawDef, ...] = ()   # врождённые недостатки
```

**Правило безопасности выражения:** `expr` **не** исполняется через `eval`. Компилируется `rulesets/expr.py` — мини-парсер на 120 строк, поддерживающий только: числа, идентификаторы из контекста, `+ - * // %`, скобки и вызовы из `SAFE_FUNCS = {mod, min, max, hp_factor, prof_bonus, spell_slots_for, track_index}`. Попытка `__`, `import`, `.` вне числового литерала → `RulesetValidationError`.

### 3.3 Progression

```python
@dataclass(frozen=True)
class TrackStep:
    id: str                       # "9" | "core" | "level_42" | "qi_condensation"
    order: int                    # 1..N, порядок роста
    title: str
    unlock: dict = field(default_factory=dict)   # что открывается

@dataclass(frozen=True)
class AccumulateDef:
    resource: str                 # "digestion" | "xp" | "qi"
    from_field: str               # поле из LLM-JSON: "acting_gain" | "cultivation_gain"
    scale_handler: str | None     # имя хендлера: "lotm_scaled_gain" | None
    per_action_cap: int | None    # максимум за один ход

@dataclass(frozen=True)
class Requirement:
    resource: str
    op: str                       # ">=" | "<=" | "==" | ">" | "<"
    value: int | str              # литерал либо имя выражения

@dataclass(frozen=True)
class GrantDef:
    at_step: str                  # "7"
    kind: str                     # "feat" | "ability" | "resource_max" | "stat"
    args: dict

@dataclass(frozen=True)
class Transition:
    from_step: str; to_step: str
    allowed_paths: tuple[str, ...] | None   # LOTM: смена пути на ступени 5
    cost: dict                              # {"spell_slots": 1}

@dataclass(frozen=True)
class Progression:
    track:       tuple[TrackStep, ...]
    ascending:   bool                       # LOTM=False (9→0), LitRPG=True
    accumulate:  AccumulateDef
    requirements: tuple[Requirement, ...]
    on_advance:  dict                       # {"reset": [...], "refill": [...], "effects": [...]}
    grants:      tuple[GrantDef, ...] = ()
    transitions: tuple[Transition, ...] = ()
```

**Почему `ascending`:** это единственный флаг, который переворачивает сравнение ступеней. LOTM: `order(9)=1 … order(0)=10`, движение «вверх по order» = понижение номера. LitRPG: `order(level_1)=1 … order(level_100)=100`. Ни одного `if world == "lotm"` в ядре.

### 3.4 ResourceDef

```python
@dataclass(frozen=True)
class RegenDef:
    on_rest: str | None = None         # "full" | "half" | "none"
    on_turn: str | None = None         # "expr"
    on_combat_start: str | None = None # "reset"
    per_day: str | None = None

@dataclass(frozen=True)
class ResourceDef:
    key: str; label: str
    min: int = 0
    max: int | str = 100               # литерал или выражение
    regen: RegenDef = RegenDef()
    on_zero:  str | None = None        # "gray_fog" | "insanity" | "death" | "tribulation"
    on_max:   str | None = None
    visible: bool = True               # показывать ли в UI-баре
```

LOTM: `sanity {min:5,max:100,on_zero:"insanity"}`, `spirit_slots {max:"spell_slots_for"}`, `path_res {max:"PATHWAY_MECHANICS.max_base", regen:{on_combat_start:"reset"}}`.
Культивация: `qi {max:"max_qi", regen:{per_day:"spirit*2"}}`, `karma {max:100,on_max:"tribulation"}`.
**Один и тот же виджет UI** рисует оба.

### 3.5 AbilityCatalog / CombatConfig / CheckConfig / NarrativeConfig

```python
@dataclass(frozen=True)
class AbilityDef:
    id: str
    step: str                     # к какой ступени привязана
    branch: str | None            # "a"/"b" | None (нет веток — сразу активна)
    action: str                   # "action" | "bonus" | "reaction" | "passive"
    cost: dict = field(default_factory=dict)          # {"slot_rank": 2} | {"qi": 30}
    cooldown: int = 0
    once_per_battle: bool = False
    effect_handler: str = "damage"                    # из EFFECT_HANDLERS
    args: dict = field(default_factory=dict)          # {"dice":"3d8","save":"dex","dc":"8+prof+mod"}

@dataclass(frozen=True)
class AbilityCatalog:
    source_ref: str | None        # "lotm_paths_*" → данные берутся оттуда
    defs: tuple[AbilityDef, ...] = ()

@dataclass(frozen=True)
class CombatConfig:
    kinds: tuple[str, ...] = ("attack", "ability", "stunt", "special")
    kinds_handler: dict[str, str] = field(default_factory=dict)
    damage_types: tuple[str, ...] = ("physical",)
    death_handler: str = "gray_fog"     # LOTM: "gray_fog"; иначе "death"
    victory_hook: str | None = "lotm_victory"

@dataclass(frozen=True)
class CheckConfig:
    kind: str = "d20"                                   # d20 | dice_pool | percentile | threshold
    config: dict = field(default_factory=dict)          # dice_pool: {"sides":10,"threshold":7}
    dc_base: int = 10
    crit_rules: dict = field(default_factory=dict)

@dataclass(frozen=True)
class NarrativeConfig:
    system_prompt_ref: str | None       # ссылка на текстовый шаблон
    style: str = "canon"
    constraints: tuple[str, ...] = ()   # канон-запреты из данных, а не из кода
    sections: tuple[str, ...] = ()      # порядок секций промпта
```

---

## 4. Схема взаимодействия модулей (последовательности)

### 4.1 Ход игрока (сюжет)

```
h_story.on_free_text_story(text)
  │
  ├─ ctx = EngineContext.for_user(uid)                 # 1. резолв мира и правил
  │      ├─ char, session = db.get_character/get_story_session
  │      ├─ world  = char.world_id or session.world_id or config.WORLD_PACK
  │      ├─ rid    = char.ruleset_id or session.ruleset_id or "lotm"
  │      ├─ ver    = session.ruleset_version or "1.0.0"
  │      └─ ruleset = load_ruleset(rid, ver)           # точная версия!
  │
  ├─ key, dc = engine.checks.classify(text, ctx)       # 2. что и с какой Сл
  │
  ├─ prompt = engine.narrative.build(ctx, text)        # 3. сборка промпта
  │      ├─ sections[0]=system   ← ruleset.narrative.system_prompt_ref
  │      ├─ sections[1]=world    ← lore_ref (WORLD_META, календарь)
  │      ├─ sections[2]=character← character.derive() (pathway/seq/статы/умения)
  │      ├─ sections[3]=memory   ← engine.memory.load(session)
  │      └─ sections[4]=turn     ← text, roll_info, mode
  │
  ├─ data = await llm(prompt)                          # 4. LLM → JSON (14 полей)
  │
  ├─ delta = engine.character.apply_llm_delta(ctx, data)   # 5. применение, ВСЕ клампы тут
  │      ├─ 5.1 engine.progression.accumulate(ctx, data)   ← digest/qi/xp
  │      ├─ 5.2 engine.resources.spend/regen(ctx, data)    ← sanity/qi/slots
  │      ├─ 5.3 engine.abilities.reward(ctx, data)         ← артефакты
  │      ├─ 5.4 engine.inventory.apply(ctx, data)
  │      ├─ 5.5 engine.effects.apply(ctx, data)
  │      └─ 5.6 guards: hp>=1, san in [5,100], dig in [0,100]   ← из ResourceDef.min/max
  │
  ├─ engine.memory.update(ctx, session, data)          # 6. summary/clues/consequences
  │
  └─ db.update_character(...) + db.update_story_session(...)   # 7. ОДНА транзакция на ход
```

**Что изменилось по сравнению с сегодняшним днём:** шаги 5.1–5.6 сейчас размазаны по `_apply_ai_memory_and_state` (142 строки) и частично по `combat_engine`. После рефакторинга каждый шаг — отдельная функция с явным контрактом, что делает возможным **дифференциальное тестирование** (T3/T4/T5).

### 4.2 Повышение ступени

```
h_promote.cb_do()
  │
  ├─ ctx = EngineContext.for_user(uid)
  ├─ state = engine.campaign.hydrate(ctx, char, session)     # legacy → state_json
  │
  ├─ ok, why = engine.progression.check_requirements(ctx, state)
  │      ├─ LOTM: [{"resource":"digestion","op":">=","value":100}]
  │      └─ Культивация: [{"resource":"qi",...}, {"resource":"karma","op":"<=","value":40}]
  │         └─ не прошло → возврат с человекочитаемой причиной (не 500)
  │
  ├─ tr = engine.progression.next_transition(ctx, state)      # step + allowed_paths
  │      └─ LOTM seq=5 → transitions разрешает смену пути (Колесо Фортуны)
  │
  ├─ plan = engine.progression.plan_advance(ctx, state, tr)
  │      ├─ вычислить новые derived (max_hp через expr ruleset)
  │      ├─ on_advance.reset = ["digestion"]
  │      ├─ on_advance.refill = ["sanity","spirit_slots"]
  │      └─ grants: черты по GrantDef(at_step=...)
  │
  └─ db.update_character(**plan.fields)    # те же имена полей, что сейчас
```

**Совместимость:** `plan.fields` для LOTM — ровно те же ключи, что сегодня формирует `_apply_promote` (`sequence`, `pathway`, `char_class`, `sanity`, `digestion`, `saves`, `level`, `max_hp`, `hp`, `hit_dice_left`, `spell_slots`, `pathway_choices`). Значит golden-тест T4 сравнивает словари напрямую.

### 4.3 Боевой раунд

```
engine.combat.run_round(ctx, enemy, kind, **kw)
  │
  ├─ handler_name = ruleset.combat.kinds_handler.get(kind, kind)
  ├─ handler = COMBAT_KINDS[handler_name]        # белый список, не getattr по строке из пака
  ├─ outcome = handler(ctx, enemy, **kw)
  │
  ├─ if outcome.enemy_hp <= 0:
  │     ctx.ruleset.combat.victory_hook  →  engine.progression.accumulate(victory)
  │     (LOTM: lotm_victory → +3% seq>=7 / +2%)
  │
  ├─ elif outcome.player_hp <= 0:
  │     ruleset.combat.death_handler  →  "gray_fog" | "death"
  │     (LOTM: gray_fog → hp=max_hp//2, sanity-=15, клапан из ResourceDef.on_zero)
  │
  └─ enemy_attack()  →  ruleset.combat.kinds["attack"]
```

### 4.4 Загрузка правил (валидация на старте, не в бою)

```
load_ruleset("lotm", "1.0.0")
  │
  ├─ канонический id/version → нормализация
  ├─ кэш: (id, version) → Ruleset
  ├─ точной версии нет? → искать совместимую по major → WARN в лог
  ├─ min_engine_version > ENGINE_VERSION? → RulesetValidationError (fail-fast)
  ├─ validators.check_refs(ruleset):
  │     ├─ каждый effect_handler ∈ EFFECT_HANDLERS
  │     ├─ каждый kinds_handler   ∈ COMBAT_KINDS
  │     ├─ каждый scale_handler   ∈ SCALE_HANDLERS
  │     ├─ каждый regen/on_zero   ∈ RESOURCE_HOOKS
  │     ├─ каждый expr парсится mini-parser-ом (без eval)
  │     └─ ссылки на track-шаги существуют
  └─ freeze() → immutable Ruleset
```

**Fail-fast критичен:** мир с опечаткой в имени обработчика не должен доехать до прода и упасть посреди боя у 100 игроков. Ошибка ловится при загрузке реестра — то есть при старте процесса.

---

## 5. Сопоставление: где живёт LOTM после рефакторинга

| Механика LOTM | Было | Станет | Изменение поведения |
|---|---|---|---|
| 22 пути, ветки, способности | `worlds/lotm_pack.py`, `lotm_paths_*` | **там же** (`lore_ref="worlds.lotm_pack"`) | нет |
| Математика (HP-фактор, слоты, проф) | `lotm_pack` + `rules.sequence_max_hp` | `lotm_pack` + `expr` в Ruleset | нет (сверка T1) |
| Переваривание | `_scaled_digestion_gain` (h_story) | `SCALE_HANDLERS["lotm_scaled_gain"]` | нет (сверка T3) |
| Рассудок | колонка + `get_passive_voices` + Серый Туман | `ResourceDef(sanity, on_zero="insanity")` + `combat.death_handler="gray_fog"` | нет (сверка T5) |
| Повышение | `h_promote._apply_promote` | `engine.progression.advance` | нет (сверка T4) |
| Черты | `h_perks` + `FEATS` | `GrantDef` + `h_perks` как хендлеры модификаторов | нет |
| Метод Отыгрыша | `ACTING_PRINCIPLES` + протокол `acting_gain` | `AccumulateDef(from_field="acting_gain")` | нет |
| Запреты канона | текст промпта | `NarrativeConfig.constraints` | **да, но эквивалентно** (сверка T6: диф промпта пуст) |
| Экономика | `db.try_consume_turn` | **не трогаем** | нет |

---

## 6. Безопасность: почему Ruleset нельзя использовать как вектор атаки

| Угроза | Защита |
|---|---|
| Пак содержит `"handler": "__import__('os').system(...)"` | Обработчики резолвятся **только** по ключу в `EFFECT_HANDLERS`; строка не исполняется |
| Пак содержит `expr: "__import__('os')"` | `expr` парсится мини-парсером; идентификатор вне `SAFE_FUNCS` и вне контекста → отказ |
| Пак пытается `import` свой модуль | `loader` работает по **белому списку** `REGISTRY` (dict id→модуль), `importlib` по имени пака запрещён |
| Пак подсовывает огромный `track` (10⁶ шагов) | `validators` лимиты: `max_track=1000`, `max_abilities=5000`, `max_expr_len=200` |
| Пак ломает баланс экономики | Экономика **вне** Ruleset: ходы/звёзды/VIP — в `config`/`db`, пак их не видит |
| Версия пака откатывает уже начатую кампанию | Кампания держит `ruleset_version`; `load_ruleset` берёт **точную** версию |
| Пак вызывает `rules.*` напрямую | Пак — frozen dataclass; исполнение только через `EngineContext` |

**Итог:** сторонний автор мира описывает **данные и параметры**. Сложные механики реализуют **проверенные обработчики ядра**. Это ровно требование ТЗ.

---

## 7. Порядок сборки (зависимости между модулями)

```
schema.py ──► validators.py ──► loader.py ──► builtin/lotm.py
   │                              │              │
   │                              │              └─► adapters/legacy_worldpack.py ──► worlds/lotm_pack
   │                              │
   │                              └─► expr.py (мини-парсер, без eval)
   │
   └──► engine/context.py ──► campaign.py ──► character.py
                                   │              │
                                   ├─► memory.py  ├─► progression.py ──► resources.py
                                   │              ├─► abilities.py   ──► effects.py
                                   │              └─► inventory.py
                                   │
                                   └─► checks.py ──► combat.py
                                                          │
                                                          └─► narrative.py
```

Правило: **снизу вверх, без циклов**. `engine` никогда не импортирует `worlds` напрямую — только через `lore_ref` в `Ruleset`.

---

## 8. План внедрения по флагам

| Флаг в `.env` | Что включает | Откат |
|---|---|---|
| `FEATURE_RULESET=0` (default) | ничего, поведение 1:1 как сегодня | — |
| `FEATURE_RULESET_PROGRESSION=1` | `engine.progression` вместо `h_promote._apply_promote` | выставить 0 |
| `FEATURE_RULESET_RESOURCES=1` | `engine.resources` вместо хардкода digestion/sanity | выставить 0 |
| `FEATURE_RULESET_COMBAT=1` | `engine.combat` вместо `if/elif` в `run_round` | выставить 0 |
| `FEATURE_RULESET_NARRATIVE=1` | `engine.narrative` вместо сборки в `_call_ai_gm` | выставить 0 |
| `FEATURE_RULESET=1` | всё вместе + чтение `world_id` из кампании | выставить 0 |

Каждый флаг включается **отдельно** и только после зелёного соответствующего golden-теста (T3/T4/T5/T6). Ни один флаг не включает миграцию данных — она аддитивна и происходит на старте `init_db()` всегда.

---

## 9. Что НЕ входит в эту архитектуру (сознательно)

- **Исполняемые плагины авторов.** Только данные + белый список обработчиков.
- **Второй инстанс БД / мультитенантность.** Один SQLite, `world_id` как атрибут кампании.
- **Замена `lotm_data`.** 24 модуля держат статический импорт; ломать нельзя.
- **Переписывание `h_story.py` целиком.** Только вынос сборки промпта и применения Δ.
- **Миграция `race`/`faction`/`level`/`tp`.** Наследие остаётся; чистка — отдельная задача после стабилизации.
- **Рецепты зелий как механика.** В LOTM их нет в коде; появится вместе с `engine/abilities` как данные, не как хардкод.

---

## 10. Критерии готовности архитектуры (Definition of Done)

1. `rulesets/builtin/lotm.py` существует, `load_ruleset("lotm","1.0.0")` проходит валидацию.
2. **T1** зелёный: адаптер бит-в-бит совпадает с текущими функциями на 25×10×3×4 комбинациях.
3. **T2** зелёный: копия `data/bot.db` (4 персонажа, 26 сессий) читается новым ядром без изменения файла.
4. **T3/T4/T5** зелёные: 0 расхождений old-vs-new на golden-фикстурах.
5. **T7** зелёный: пак с вредоносным handler/expr отвергнут на загрузке.
6. **T11** зелёный: культивационный PoC проходит 20 ходов и прорыв, `lotm_data` не вызывается.
7. `FEATURE_RULESET=1` на копии БД — 7 дней без единого `ERROR` и с идентичной телеметрией прогресса.
8. Все 5 существующих тестовых файлов (69 тестов + `test_world_packs`) зелёные **без правок**.
