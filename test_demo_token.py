"""test_demo_token.py — приватные демо-ссылки: валидный / истёкший / невалидный токен,
изоляция от Telegram initData и лимит ходов.

Запуск:  python test_demo_token.py
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import time
import unittest
from urllib.parse import quote

# Изолированное окружение: своя БД и тестовый BOT_TOKEN для проверки initData.
_TMP = tempfile.mkdtemp(prefix="lotm_demo_test_")
os.environ["DB_PATH"] = os.path.join(_TMP, "test_demo.db")
os.environ["FSM_DB_PATH"] = os.path.join(_TMP, "test_demo_fsm.db")
os.environ["BOT_TOKEN"] = "test:token"
os.environ["LLM_API_KEY"] = ""
os.environ["DEV_MODE"] = "0"
os.environ["ALLOW_ANON_WEB"] = "0"

import config  # noqa: E402
import db  # noqa: E402
import web_app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

H = {"Content-Type": "application/json"}


def sign_init_data(user_id: int, auth_date: int | None = None) -> str:
    """Собирает валидный Telegram WebApp initData с HMAC-подписью (как настоящий клиент)."""
    data = {
        "auth_date": str(int(auth_date if auth_date is not None else time.time())),
        "query_id": "AAH-test",
        "user": json.dumps({"id": user_id, "first_name": "Test"}, separators=(",", ":")),
    }
    check_string = "\n".join(f"{k}={data[k]}" for k in sorted(data))
    secret_key = hmac.new(b"WebAppData", config.BOT_TOKEN.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
    return "&".join(f"{k}={quote(str(v), safe='')}" for k, v in data.items())


class DemoTokenTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        await db.init_db()
        self.client = TestClient(web_app.app)
        self.token = "demo_token_valid_test_0001"
        self.demo_uid = 7_700_123_456
        await db.create_demo_token(
            token=self.token, demo_user_id=self.demo_uid, label="Yuewen", ttl_hours=72, max_turns=3
        )
        # Демо-аккаунт был создан раньше с русским языком — проверяем авто-английский.
        await db.get_story_session(self.demo_uid)

    # ---------- 1. Валидный токен даёт живую сессию под demo_user_id ----------
    async def test_valid_token_authorizes_demo_user(self):
        r = self.client.get(f"/api/state/{self.demo_uid}", headers={"X-Demo-Token": self.token})
        self.assertEqual(r.status_code, 200, r.text)
        body = r.json()
        self.assertTrue(body.get("is_demo"), "Клиент должен знать, что это демо-сессия")
        self.assertFalse(body.get("is_dev"), "Чит-панель в демо-режиме запрещена")

    async def test_valid_token_from_query_param(self):
        r = self.client.get(f"/api/state/{self.demo_uid}?demo_token={self.token}")
        self.assertEqual(r.status_code, 200, r.text)

    async def test_demo_session_language_is_english(self):
        self.client.get(f"/api/state/{self.demo_uid}", headers={"X-Demo-Token": self.token})
        session = await db.get_story_session(self.demo_uid)
        self.assertEqual(str(session.get("lang")), "en", "Демо-сессия должна говорить по-английски")

    # ---------- 2. Токен работает даже если в URL заявлен другой user_id ----------
    async def test_token_overrides_requested_uid(self):
        # Гость не может подсмотреть чужой uid: авторизуем строго под demo_user_id.
        r = self.client.get("/api/state/1", headers={"X-Demo-Token": self.token})
        self.assertEqual(r.status_code, 200, r.text)

    # ---------- 3. Истёкший токен -> 403 ----------
    async def test_expired_token_rejected(self):
        expired = "demo_token_expired_test_0002"
        await db.create_demo_token(token=expired, demo_user_id=7_700_999_001, label="old", ttl_hours=-1)
        r = self.client.get(f"/api/state/7700999001", headers={"X-Demo-Token": expired})
        self.assertEqual(r.status_code, 403, "Истёкший демо-токен должен давать 403")
        self.assertEqual(r.json().get("demo"), "invalid")

    # ---------- 4. Невалидный токен -> 403 ----------
    async def test_unknown_token_rejected(self):
        r = self.client.get(f"/api/state/{self.demo_uid}", headers={"X-Demo-Token": "definitely-not-a-token"})
        self.assertEqual(r.status_code, 403, "Несуществующий токен должен давать 403")
        self.assertEqual(r.json().get("demo"), "invalid")

    # ---------- 5. Демо-uid без токена -> 403 (аккаунт нельзя угадать) ----------
    async def test_demo_uid_without_token_rejected(self):
        r = self.client.get(f"/api/state/{self.demo_uid}")
        self.assertEqual(r.status_code, 403, "Зарезервированный демо-uid без токена запрещён")

    # ---------- 6. Изоляция от initData ----------
    async def test_valid_init_data_ignores_demo_token(self):
        """Подписанный initData главнее: демо-токен не может подменить реального игрока."""
        real_uid = 665_000_111
        init_data = sign_init_data(real_uid)
        r = self.client.get(
            f"/api/state/{real_uid}",
            headers={"X-Telegram-Init-Data": init_data, "X-Demo-Token": self.token},
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertFalse(r.json().get("is_demo"), "Запрос с initData не должен считаться демо")

    async def test_demo_token_cannot_impersonate_telegram_user(self):
        """С токеном нельзя выдать себя за другого: авторизуем под demo_user_id, не под чужим."""
        other_uid = 665_000_222
        r = self.client.get(f"/api/state/{other_uid}", headers={"X-Demo-Token": self.token})
        self.assertEqual(r.status_code, 200)
        # Состояние вернулось для демо-аккаунта, а не для чужого uid
        state_other = await db.get_character(other_uid)
        self.assertIsNone(state_other, "Чужой аккаунт не должен быть тронут демо-запросом")

    async def test_broken_init_data_still_403_with_demo_token(self):
        """Подделанная подпись initData — по-прежнему 403, демо-токен не «спасает»."""
        forged = sign_init_data(665_000_333).replace("hash=", "hash=dead")
        r = self.client.get(
            f"/api/state/{self.demo_uid}",
            headers={"X-Telegram-Init-Data": forged, "X-Demo-Token": self.token},
        )
        self.assertEqual(r.status_code, 403, "Поддельный initData должен отклоняться")

    # ---------- 7. Лимит ходов демо-ссылки ----------
    async def test_demo_turn_counter(self):
        ok = await db.consume_demo_turn(self.token, 3)
        self.assertTrue(ok)
        rec = await db.get_demo_token(self.token)
        self.assertEqual(int(rec["used_turns"]), 1)
        # Возврат хода при сбое ИИ откатывает счётчик
        await db.refund_demo_turn(self.token)
        rec = await db.get_demo_token(self.token)
        self.assertEqual(int(rec["used_turns"]), 0, "refund_demo_turn должен откатывать счётчик")

    async def test_demo_turn_limit_enforced(self):
        for _ in range(3):
            self.assertTrue(await db.consume_demo_turn(self.token, 3))
        self.assertFalse(await db.consume_demo_turn(self.token, 3), "Четвёртый ход должен быть отклонён")

    # ---------- 8. Демо-аккаунт не может платить ----------
    async def test_demo_cannot_create_invoice(self):
        r = self.client.post(
            "/api/shop/invoice",
            json={"user_id": self.demo_uid, "pack_id": "turns_40"},
            headers={**H, "X-Demo-Token": self.token},
        )
        self.assertIn(r.status_code, (403, 503), r.text)

    # ---------- 9. Демо-аккаунт не имеет доступа к чит-панели ----------
    async def test_demo_cannot_use_dev_cheat(self):
        r = self.client.post(
            "/api/dev/cheat",
            json={"user_id": self.demo_uid, "action": "inf_resources"},
            headers={**H, "X-Demo-Token": self.token},
        )
        self.assertEqual(r.status_code, 403, "Чит-панель в демо-режиме должна быть закрыта")

    # ---------- 10. Отзыв токена ----------
    async def test_revoke_token(self):
        self.assertTrue(await db.revoke_demo_token(self.token))
        r = self.client.get(f"/api/state/{self.demo_uid}", headers={"X-Demo-Token": self.token})
        self.assertEqual(r.status_code, 403, "Отозванный токен должен перестать работать")

    # ---------- 11. Обычный анонимный доступ не сломан ----------
    async def test_regular_anon_still_works_when_allowed(self):
        old = config.ALLOW_ANON_WEB
        config.ALLOW_ANON_WEB = True
        try:
            r = self.client.get("/api/state/675000444")
            self.assertEqual(r.status_code, 200, "Обычный браузерный uid не должен ломаться")
            self.assertFalse(r.json().get("is_demo"))
        finally:
            config.ALLOW_ANON_WEB = old


if __name__ == "__main__":
    unittest.main()
