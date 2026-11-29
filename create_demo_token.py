"""create_demo_token.py — приватные демо-ссылки для внешних партнёров (без Telegram).

Зачем: инвестор или лицензиар открывает ссылку в обычном браузере (Chrome/Edge на ПК,
без Telegram-клиента) и сразу играет живую сессию с ИИ-Мастером под изолированным
демо-аккаунтом. initData-авторизация Mini App при этом не меняется.

Примеры:

    python create_demo_token.py --label "Yuewen Zhao" --hours 72 --turns 25
    python create_demo_token.py --label "Yuewen Zhao" --base-url https://creatureofnight.online
    python create_demo_token.py --list
    python create_demo_token.py --revoke <token>

Ссылка печатается в stdout (по умолчанию английский интерфейс: &lang=en).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import secrets
import sys
import time

import config  # noqa: E402  (нужен, чтобы DB_PATH читался из .env до импорта db)
import db  # noqa: E402

DEFAULT_BASE_URL = os.getenv("DEMO_BASE_URL", "").strip() or (
    config.WEBAPP_URL or "https://creatureofnight.online"
).rstrip("/")

# Демо-аккаунты живут в зарезервированном диапазоне 7 700 000 000 – 7 799 999 999.
# web_app.py отказывает в доступе к такому uid без действующего демо-токена,
# поэтому угадать чужой демо-аккаунт по URL невозможно.
DEMO_UID_RANGE_START = 7_700_000_000
DEMO_UID_RANGE_END = 7_799_999_999


def _new_demo_uid() -> int:
    """Случайный uid из демо-диапазона (каждый токен = отдельный изолированный сейв)."""
    return secrets.randbelow(DEMO_UID_RANGE_END - DEMO_UID_RANGE_START + 1) + DEMO_UID_RANGE_START


def _new_token() -> str:
    """32 байта энтропии в url-safe виде: 43 символа, перебор нереалистичен."""
    return secrets.token_urlsafe(32)


def demo_url(token: str, base_url: str = "", lang: str = "en") -> str:
    base = (base_url or DEFAULT_BASE_URL).rstrip("/")
    return f"{base}/?demo_token={token}&lang={lang}"


async def _create(args) -> int:
    await db.init_db()
    token = _new_token()
    demo_uid = _new_demo_uid()
    label = (args.label or "").strip()
    rec = await db.create_demo_token(
        token=token,
        demo_user_id=demo_uid,
        label=label,
        ttl_hours=int(args.hours),
        max_turns=int(args.turns),
    )
    url = demo_url(token, args.base_url, args.lang)
    expires = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(rec["expires_at"]))
    print("=" * 72)
    print("DEMO LINK CREATED")
    print("=" * 72)
    print(f"label        : {label or '(no label)'}")
    print(f"token        : {token}")
    print(f"demo_user_id : {demo_uid}")
    print(f"expires_at   : {expires}  ({args.hours}h)")
    print(f"turn limit   : {args.turns} AI turns")
    print(f"language     : {args.lang}")
    print("-" * 72)
    print(url)
    print("=" * 72)
    print("Отправляйте ссылку лично адресату. Она не индексируется и не публикуется.")
    return 0


async def _list(_args) -> int:
    await db.init_db()
    rows = await db.list_demo_tokens()
    now = int(time.time())
    if not rows:
        print("Демо-токенов нет.")
        return 0
    print(f"{'token':<46} {'label':<20} {'uid':>12} {'used':>9} {'status':>10}")
    print("-" * 100)
    for r in rows:
        exp = int(r.get("expires_at") or 0)
        status = "active" if exp > now else ("revoked" if exp == 0 else "expired")
        used = f"{int(r.get('used_turns') or 0)}/{int(r.get('max_turns') or 0)}"
        label = (r.get("label") or "")[:19]
        print(f"{r['token']:<46} {label:<20} {int(r['demo_user_id']):>12} {used:>9} {status:>10}")
    return 0


async def _revoke(args) -> int:
    await db.init_db()
    ok = await db.revoke_demo_token(args.revoke)
    print("Токен отозван." if ok else "Токен не найден.")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Приватные демо-ссылки браузерного доступа к игре (без Telegram)."
    )
    parser.add_argument("--label", default="", help="Кому выдан токен (для аудита)")
    parser.add_argument("--hours", type=int, default=72, help="Срок жизни в часах (по умолчанию 72)")
    parser.add_argument("--turns", type=int, default=25, help="Лимит ходов ИИ (по умолчанию 25)")
    parser.add_argument("--lang", default="en", help="Язык интерфейса сессии (по умолчанию en)")
    parser.add_argument("--base-url", default="", help="Базовый URL вместо WEBAPP_URL из .env")
    parser.add_argument("--list", action="store_true", help="Показать все выданные токены")
    parser.add_argument("--revoke", default="", help="Отозвать токен по значению")
    args = parser.parse_args(argv)

    if args.list:
        return asyncio.run(_list(args))
    if args.revoke:
        return asyncio.run(_revoke(args))
    return asyncio.run(_create(args))


if __name__ == "__main__":
    sys.exit(main())
