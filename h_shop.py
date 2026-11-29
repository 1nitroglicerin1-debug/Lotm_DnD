"""Магазин Святилища Серого Тумана (Telegram Stars XTR): Ходы, Печати Судьбы, Артефакты и VIP."""
from __future__ import annotations

import time
from urllib.parse import quote

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)

import config
import db
import h_perks
import lotm_data as lotm
import rules
import ui
from filters_admin import is_admin
from ui import btn, esc

router = Router()

ARTIFACT_FEATS = (
    "sealed_artifact_attack",
    "sealed_artifact_defense",
    "historical_void_walk",
    "otherworldly_sense",
)

def _meta() -> dict:
    """Паспорт активного мира. Читаем через модуль (а не константу),
    чтобы смена WORLD_PACK подхватывалась без переимпорта h_shop."""
    return getattr(lotm, "WORLD_META", None) or {}


def _shop_name(lang: str) -> str:
    meta = _meta()
    if lang == "en":
        return meta.get("shop_en", "Sanctuary above the Gray Fog")
    return meta.get("shop_ru", "Святилище Серого Тумана")


def _hub_name(lang: str) -> str:
    meta = _meta()
    if lang == "en":
        return meta.get("hub_en", "Gray Fog")
    return meta.get("hub_ru", "Серый Туман")


def _club_name(lang: str = "ru") -> str:
    meta = _meta()
    if lang == "en":
        return meta.get("tarot_club_en", "Tarot Club")
    return meta.get("tarot_club_ru", "Клуб Таро")


def _beyonder_plural(lang: str = "ru") -> str:
    meta = _meta()
    if lang == "en":
        return meta.get("beyonder_plural_en", "Beyonders")
    return meta.get("beyonder_plural_ru", "Потусторонних")


def _share_text() -> str:
    """Текст кнопки «поделиться»: название мира + жанр, уже URL-экранированный."""
    meta = _meta()
    title = meta.get("title_genitive_ru", meta.get("title_ru", "Повелителя Тайн"))
    pathway = meta.get("pathway_ru", "Путь")
    return quote(f"Попробуй крутую RPG по «{title}» с ИИ-Мастером и 22 {pathway}ями!")


PACKS: dict[str, dict] = {
    "turns_40": {
        "title_ru": "🕯 40 Ходов Духовности",
        "title_en": "🕯 40 Spirituality Turns",
        "desc_ru": "Мгновенно добавляет +40 сюжетных ходов сверх дневного лимита.",
        "desc_en": "Instantly adds +40 story turns on top of your daily allowance.",
        "stars": 65,
        "turns": 40,
        "fate": 0,
        "heal": False,
        "artifact": False,
        "vip_days": 0,
    },
    "fate_pack": {
        "title_ru": "🎲 5 Печатей Судьбы + Очищение Рассудка",
        "title_en": "🎲 5 Fate Rerolls + Sanity Cleansing",
        "desc_ru": "5 Печатей для переброса проваленных бросков d20 с Преимуществом (2d20) + 100% ОЗ и Рассудка.",
        "desc_en": "5 Fate Seals to reroll failed d20 checks with Advantage (2d20) + 100% HP and Sanity restoration.",
        "stars": 55,
        "turns": 10,
        "fate": 5,
        "heal": True,
        "artifact": False,
        "vip_days": 0,
    },
    "artifact_box": {
        "title_ru": "🏺 Реликвия: Запечатанный Артефакт",
        "title_en": "🏺 Relic: Sealed Artifact",
        "desc_ru": "Открывает на выбор 1 мистический Запечатанный Артефакт (или Черту) в профиль + 25 ходов.",
        "desc_en": "Unlocks 1 canonical Sealed Artifact (or Beyonder Feat) of your choice + 25 story turns.",
        "stars": 110,
        "turns": 25,
        "fate": 1,
        "heal": False,
        "artifact": True,
        "vip_days": 0,
    },
    "vip_30": {
        "title_ru": f"👑 {_shop_name('ru')} (VIP 30 дней)",
        "title_en": f"👑 {_shop_name('en')} Pass (30 Days)",
        "desc_ru": f"Каждые сутки баланс пополняется до {config.VIP_DAILY_TURNS} ходов (~{config.VIP_DAILY_TURNS * 30} за месяц), двойная глубина памяти летописи ИИ, +3 Печати Судьбы и полное исцеление!",
        "desc_en": f"Every day your balance refills up to {config.VIP_DAILY_TURNS} turns (~{config.VIP_DAILY_TURNS * 30} per month), 2x AI chronicle memory, +3 Fate Seals & full restoration!",
        "stars": 390,
        "turns": config.VIP_START_POOL,
        "fate": 3,
        "heal": True,
        "artifact": False,
        "vip_days": 30,
        "vip_plan": "vip",
    },
    "vip_plus_30": {
        "title_ru": "👑 Святилище+ (VIP 30 дней, глубокий туман)",
        "title_en": "👑 Sanctuary+ (30 Days, Deep Fog)",
        "desc_ru": f"Ежедневно до {config.VIP_PLUS_DAILY_TURNS} ходов (~{config.VIP_PLUS_DAILY_TURNS * 30} за месяц), двойная память летописи, +5 Печатей Судьбы и полное исцеление!",
        "desc_en": f"Up to {config.VIP_PLUS_DAILY_TURNS} turns every day (~{config.VIP_PLUS_DAILY_TURNS * 30} per month), 2x chronicle memory, +5 Fate Seals & full restoration!",
        "stars": 590,
        "turns": config.VIP_PLUS_START_POOL,
        "fate": 5,
        "heal": True,
        "artifact": False,
        "vip_days": 30,
        "vip_plan": "plus",
    },
}


def shop_kb(lang: str = "ru") -> InlineKeyboardMarkup:
    is_en = lang == "en"
    rows: list[list[InlineKeyboardButton]] = []
    for pid, p in PACKS.items():
        title = p["title_en"] if is_en else p["title_ru"]
        rows.append([btn(f"{title} — {p['stars']} ⭐️", f"shop:buy:{pid}")])
    if config.TRIBUTE_LINK:
        card_label = "💳 Pay with Card (International)" if is_en else "💳 Оплатить картой (Tribute)"
        rows.append([InlineKeyboardButton(text=card_label, url=config.TRIBUTE_LINK)])
    ref_label = (
        "🃏 Invite a Friend (+10 ⚡ & +1 🎲 FREE)" if is_en
        else f"🃏 {_club_name('ru')}: Пригласить друга (+10⚡ и +1🎲)"
    )
    rows.append([btn(ref_label, "shop:ref")])
    back_label = "🌫 Back to Story" if is_en else "🌫 Вернуться в сюжет"
    rows.append([btn(back_label, "st:resume")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def shop_text(session: dict) -> str:
    lang = session.get("lang", "ru")
    turns = session.get("turns_left", 0)
    fate = session.get("fate_tokens", 0)
    is_vip = session.get("is_vip", False)
    vip_until = int(session.get("vip_until") or 0)
    if lang == "en":
        vip_str = f"👑 <b>ACTIVE</b> (until {time.strftime('%Y-%m-%d', time.gmtime(vip_until))}, up to {config.VIP_DAILY_TURNS}/day)" if is_vip else f"Standard ({config.FREE_DAILY_TURNS} free turns/day)"
        return (
            f"🏛 <b>{_shop_name('en')}</b>\n\n"
            f"⚡ Spirituality Turns: <b>{turns}</b> | 🎲 Fate Seals: <b>{fate}</b>\n"
            f"🔮 Status: {vip_str}\n\n"
            "• <b>40 Turns (65 ⭐️)</b> — instant energy refill to continue your story right now.\n"
            "• <b>5 Fate Seals + Full Heal (55 ⭐️)</b> — reroll failed d20 checks on your crazy plans with Advantage (2d20) + restore 100% HP & Sanity.\n"
            "• <b>Relic: Sealed Artifact (110 ⭐️)</b> — claim a powerful Sealed Artifact into your build (+25 turns).\n"
            f"• <b>Sanctuary Pass 30 Days (390 ⭐️)</b>:\n"
            f"  — <b>up to {config.VIP_DAILY_TURNS} turns EVERY DAY</b> (auto-refilled daily)\n"
            "  — <b>Expanded AI Chronicle Memory</b> (2x deeper plot & NPC memory)\n"
            "  — <b>+3 Fate Seals</b> & instant full restoration.\n"
            f"• <b>Sanctuary+ 30 Days (590 ⭐️)</b> — up to <b>{config.VIP_PLUS_DAILY_TURNS} turns EVERY DAY</b>, +5 Fate Seals."
        )
    vip_str = f"👑 <b>АКТИВЕН</b> (до {time.strftime('%d.%m.%Y', time.gmtime(vip_until))}, до {config.VIP_DAILY_TURNS} ходов/сутки)" if is_vip else f"Базовый ({config.FREE_DAILY_TURNS} бесплатных хода каждые сутки)"
    return (
        f"🏛 <b>{_shop_name('ru')}</b>\n\n"
        f"⚡ Ходов Духовности: <b>{turns}</b> | 🎲 Печатей Судьбы: <b>{fate}</b>\n"
        f"🔮 Статус: {vip_str}\n\n"
        "• <b>40 Ходов (65 ⭐️)</b> — мгновенно продолжить сюжет на самом интересном месте.\n"
        "• <b>5 Печатей Судьбы + Исцеление (55 ⭐️)</b> — переброс проваленных проверок d20 с Преимуществом (2d20), когда твой гениальный план сорвался + 100% ОЗ и Рассудка.\n"
        "• <b>Реликвия: Запечатанный Артефакт (110 ⭐️)</b> — выбор редкого Артефакта в свой билд (+25 ходов).\n"
        f"• <b>{_shop_name('ru')} — 30 дней (390 ⭐️)</b>:\n"
        f"  — баланс пополняется <b>до {config.VIP_DAILY_TURNS} ходов КАЖДЫЕ СУТКИ</b>\n"
        "  — <b>Глубокая летопись памяти ИИ</b> (вдвое больше деталей, улик и NPC)\n"
        "  — <b>+3 Печати Судьбы</b> и полное восстановление.\n"
        f"• <b>{_shop_name('ru')}+ — 30 дней (590 ⭐️)</b> — до <b>{config.VIP_PLUS_DAILY_TURNS} ходов каждые сутки</b> и +5 Печатей."
    )


@router.message(Command("shop", "vip", "donate"))
async def cmd_shop(message: Message):
    s = await db.get_story_session(message.from_user.id)
    await message.answer(shop_text(s), reply_markup=shop_kb(s.get("lang", "ru")))


@router.callback_query(F.data == "shop:open")
async def cb_shop_open(cb: CallbackQuery):
    s = await db.get_story_session(cb.from_user.id)
    await ui.safe_edit(cb.message, shop_text(s), shop_kb(s.get("lang", "ru")))
    await cb.answer()


@router.callback_query(F.data.startswith("shop:buy:"))
async def cb_shop_buy(cb: CallbackQuery, bot: Bot):
    pack_id = cb.data.split(":", 2)[2]
    pack = PACKS.get(pack_id)
    if not pack:
        await cb.answer("Пакет не найден", show_alert=True)
        return
    s = await db.get_story_session(cb.from_user.id)
    is_en = s.get("lang") == "en"
    title = pack["title_en"] if is_en else pack["title_ru"]
    desc = pack["desc_en"] if is_en else pack["desc_ru"]
    await bot.send_invoice(
        chat_id=cb.from_user.id,
        title=title,
        description=desc,
        payload=f"lotm:{pack_id}:{cb.from_user.id}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=title, amount=int(pack["stars"]))],
    )
    await cb.answer()


@router.pre_checkout_query()
async def on_pre_checkout(query: PreCheckoutQuery):
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def on_successful_payment(message: Message):
    sp = message.successful_payment
    payload = sp.invoice_payload or ""
    parts = payload.split(":")
    pack_id = parts[1] if len(parts) >= 2 else "turns_40"
    pack = PACKS.get(pack_id, PACKS["turns_40"])
    uid = message.from_user.id

    if not await db.log_payment(uid, pack_id, sp.total_amount, sp.telegram_payment_charge_id):
        return  # дубликат successful_payment (повторная доставка) — бонусы уже зачислены
    if pack["turns"] > 0:
        await db.add_turns(uid, pack["turns"])
    if pack["fate"] > 0:
        await db.add_fate_tokens(uid, pack["fate"])
    if pack["vip_days"] > 0:
        await db.activate_vip(
            uid, pack["vip_days"],
            pool=pack.get("turns"),
            plan=str(pack.get("vip_plan") or "vip"),
        )
    if pack["heal"]:
        c = await db.get_character(uid)
        if c:
            restored = rules.long_rest(c)
            await db.update_character(uid, sanity=100, **restored)

    s = await db.get_story_session(uid)
    is_en = s.get("lang") == "en"

    if pack.get("artifact"):
        c = await db.get_character(uid)
        taken = set((c or {}).get("feats") or [])
        avail = [k for k in ARTIFACT_FEATS if k not in taken] or list(lotm.FEATS.keys())
        rows = [[btn(f"🏺 {lotm.FEATS[k]['name']}", f"shop:art:{k}")] for k in avail if k in lotm.FEATS]
        rows.append([btn("🌫 В сюжет", "st:resume")])
        # Право на выбор артефакта выдаётся ТОЛЬКО после оплаты и живёт до момента выбора.
        # Раньше кнопку shop:art:<key> можно было вызвать из старого сообщения/вручную
        # и получить любую реликвию бесплатно.
        await db.update_story_session(uid, pending_artifact=1)
        await message.answer(
            f"🏺 <b>{_hub_name('ru')} открывает хранилище реликвий!</b>\n"
            "Выбери Запечатанный Артефакт (или Черту), который навсегда войдёт в твой профиль:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("🌫 Continue Story" if is_en else "🌫 Продолжить сюжет", "st:resume")]])
    title = pack["title_en"] if is_en else pack["title_ru"]
    await message.answer(
        f"✨ <b>{_hub_name('ru')} принял подношение!</b>\n"
        f"Активировано: <b>{esc(title)}</b>\n"
        f"⚡ Ходов: <b>{s['turns_left']}</b> | 🎲 Печатей Судьбы: <b>{s['fate_tokens']}</b> | 👑 VIP: <b>{'АКТИВЕН' if s['is_vip'] else 'Нет'}</b>.",
        reply_markup=kb,
    )


@router.callback_query(F.data.startswith("shop:art:"))
async def cb_pick_purchased_artifact(cb: CallbackQuery):
    key = cb.data.split(":", 2)[2]
    uid = cb.from_user.id
    c = await db.get_character(uid)
    if not c or key not in lotm.FEATS:
        await cb.answer("Сначала создай персонажа (/build)", show_alert=True)
        return
    session = await db.get_story_session(uid)
    # АНТИ-ЭКСПЛОЙТ: выбор реликвии разрешён только при оплаченном праве (pending_artifact).
    if not int(session.get("pending_artifact") or 0):
        await cb.answer("Это хранилище откроется только после подношения Святилищу (110 ⭐️).", show_alert=True)
        return
    # Атомарно «сжигаем» право выбора — повторный клик по старой кнопке уже не сработает.
    spent = await db.update_story_session(uid, pending_artifact=0)
    if int(spent.get("pending_artifact") or 0):
        await cb.answer("Право на реликвию уже использовано.", show_alert=True)
        return
    feats = list(c.get("feats") or [])
    if key not in feats:
        feats.append(key)
    con_mod = rules.ability_mod(int((c.get("stats") or {}).get("con", 10)))
    max_hp = rules.sequence_max_hp(c["pathway"], int(c["sequence"]), con_mod, feats, pathway_choices=c.get("pathway_choices"))
    uses = h_perks.reset_combat_uses({**c, "feats": feats})
    await db.update_character(uid, feats=feats, max_hp=max_hp, hp=max(int(c["hp"]), max_hp), lair_uses=uses)
    ft = lotm.FEATS[key]
    kb = InlineKeyboardMarkup(inline_keyboard=[[btn("🌫 Вернуться в сюжет", "st:resume")]])
    await ui.safe_edit(
        cb.message,
        f"🏺 Получена реликвия: <b>{esc(ft['name'])}</b>!\n<i>{esc(ft['desc'])}</i>",
        kb,
    )
    await cb.answer("Реликвия добавлена в профиль!")


@router.message(Command("lang"))
async def cmd_lang(message: Message):
    s = await db.get_story_session(message.from_user.id)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("🇷🇺 Русский", "lang:set:ru"), btn("🇬🇧 English", "lang:set:en")],
    ])
    await message.answer(
        f"🌐 Выбери язык сюжета ИИ-Мастера / Choose AI Game Master language (текущий: <b>{s['lang'].upper()}</b>):",
        reply_markup=kb,
    )


@router.callback_query(F.data.startswith("lang:set:"))
async def cb_set_lang(cb: CallbackQuery):
    lang = cb.data.split(":")[2]
    if lang not in ("ru", "en"):
        lang = "ru"
    await db.update_story_session(cb.from_user.id, lang=lang)
    msg = "🇬🇧 Language switched to <b>English</b>! Use /story to play." if lang == "en" else "🇷🇺 Язык переключён на <b>Русский</b>! Нажми /story для игры."
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [btn("🌫 Start Story (/story)" if lang == "en" else "🌫 Начать сюжет (/story)", "st:resume")],
        [btn("🔮 Create Character (/build)" if lang == "en" else "🔮 Создать персонажа (/build)", "st:go_build")],
    ])
    await ui.safe_edit(cb.message, msg, kb)
    await cb.answer()


@router.message(Command("give_turns"))
async def cmd_give_turns(message: Message):
    if not is_admin(message.from_user.id):
        return
    parts = (message.text or "").split()
    if len(parts) < 3 or not parts[1].isdigit() or not parts[2].lstrip("-").isdigit():
        await message.answer("Использование: <code>/give_turns user_id количество</code>")
        return
    s = await db.add_turns(int(parts[1]), int(parts[2]))
    await message.answer(f"✅ Игроку <code>{parts[1]}</code> начислено {parts[2]} ходов (теперь: <b>{s['turns_left']}</b>).")


@router.message(Command("give_vip"))
async def cmd_give_vip(message: Message):
    if not is_admin(message.from_user.id):
        return
    parts = (message.text or "").split()
    if len(parts) < 2 or not parts[1].isdigit():
        await message.answer("Использование: <code>/give_vip user_id [дней=30]</code>")
        return
    days = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 30
    await db.activate_vip(int(parts[1]), days)
    await message.answer(f"👑 Игроку <code>{parts[1]}</code> активировано Святилище (VIP) на <b>{days} дн.</b>!")


@router.message(Command("invite", "ref"))
async def cmd_invite(message: Message, bot: Bot):
    me = await bot.me()
    s = await db.get_story_session(message.from_user.id)
    link = f"https://t.me/{me.username}?start=ref_{message.from_user.id}"
    count = int(s.get("referrals_count") or 0)
    await message.answer(
        f"🃏 <b>Тайное Приглашение в {_club_name('ru')}</b>\n\n"
        "Отправь эту ссылку другу или в тематический чат. Как только он перейдёт по ней и нажмёт Start:\n"
        "• Ты мгновенно получишь <b>+10 Ходов Духовности ⚡</b> и <b>+1 Печать Судьбы 🎲</b>!\n"
        "• Твой друг получит <b>+5 бонусных ходов ⚡</b> на старте.\n\n"
        f"🔗 <b>Твоя ссылка:</b>\n<code>{link}</code>\n\n"
        f"👥 Уже приглашено {_beyonder_plural('ru')}: <b>{count}</b>"
    )


@router.callback_query(F.data == "shop:ref")
async def cb_shop_ref(cb: CallbackQuery, bot: Bot):
    me = await bot.me()
    s = await db.get_story_session(cb.from_user.id)
    link = f"https://t.me/{me.username}?start=ref_{cb.from_user.id}"
    count = int(s.get("referrals_count") or 0)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📤 Отправить приглашение другу",
            url=f"https://t.me/share/url?url={link}&text={_share_text()}",
        )],
        [btn(f"🏛 Назад в {_shop_name('ru')}", "shop:open")],
    ])
    await ui.safe_edit(
        cb.message,
        f"🃏 <b>Тайное Приглашение в {_club_name('ru')}</b>\n\n"
        "За каждого приглашённого друга ты получаешь <b>+10 Ходов Духовности ⚡</b> и <b>+1 Печать Судьбы 🎲</b> (а друг — +5 ходов)!\n\n"
        f"🔗 <b>Твоя личная ссылка:</b>\n<code>{link}</code>\n\n"
        f"👥 Приглашено {_beyonder_plural('ru')}: <b>{count}</b>",
        kb,
    )
    await cb.answer()
