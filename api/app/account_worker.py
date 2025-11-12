import asyncio
import logging
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.types import UserStatusOnline, UserStatusOffline
from .crud import log_user_status
from .database import AsyncSessionLocal

from datetime import datetime
from sqlalchemy import select

class AccountWorker:
    def __init__(self, account):
        self.account = account
        self.client = None
        self._log = logging.getLogger(f"Account[{account.name}]")
        self.tracked_users = [940485267]  # список ID, за кем следим
        self.previous_statuses = {}       # хранит предыдущие статусы
        self.poll_interval = 10 

    async def start(self):
        self.client = TelegramClient(
            StringSession(self.account.session_string),
            self.account.api_id,
            self.account.api_hash,
        )
        await self.client.connect()

        if not await self.client.is_user_authorized():
            self._log.error(f"❌ Аккаунт {self.account.phone} не авторизован.")
            return

        self._log.info(f"✅ Авторизован как {self.account.name}")
        self.client.add_event_handler(self._on_user_update, events.UserUpdate())
        asyncio.create_task(self._poll_tracked_users())

    async def run_forever(self):
        self._log.info("🚀 Ожидаем обновления статусов пользователей...")
        await self.client.run_until_disconnected()

    async def stop(self):
        if self.client:
            await self.client.disconnect()
            self._log.info("🔌 Отключено")


    async def _on_user_update(self, event):
        user = getattr(event, "user", None)

        # Иногда Telegram шлёт обновления без user или status
        if not user or not hasattr(user, "status") or user.status is None:
            return

        tg_id = getattr(user, "id", None)

        username = getattr(user, "username", None)

        # Проверяем тип статуса
        if isinstance(user.status, UserStatusOnline):
            new_status = True
            status_label = "ONLINE"
        elif isinstance(user.status, UserStatusOffline):
            new_status = False
            status_label = "OFFLINE"
        else:
            # Пропускаем "Recently", "LastWeek", "LastMonth" и т.п.
            return

        async with AsyncSessionLocal() as db:
            # --- Опционально: не писать подряд одинаковые статусы ---
            result = await db.execute(
                select(self.account.__class__)  # просто заглушка, чтобы база не спала
            )
            # можно заменить на реальную проверку последнего статуса, если хочешь

            await log_user_status(
                db,
                account_id=self.account.id,
                user_id=tg_id,
                username=username,
                is_online=new_status,
            )

        # Лог в консоль
        icon = "🟢" if new_status else "🔴"
        self._log.info(f"{icon} {username or tg_id} — {status_label} ({datetime.utcnow().isoformat(timespec='seconds')} UTC)")

    async def _poll_tracked_users(self):
        """Периодически опрашивает статусы целевых пользователей."""

        self._log.info(f"🕓 Запуск polling-а каждые {self.poll_interval} сек для {len(self.tracked_users)} пользователей")

        while True:
            try:
                for user_id in self.tracked_users:
                    try:
                        user = await self.client.get_entity(user_id)
                        current_status = type(user.status).__name__
                        name = getattr(user, "first_name", "Unknown")

                        prev_status = self.previous_statuses.get(user_id)
                        if prev_status is None:
                            self.previous_statuses[user_id] = current_status
                            self._log.info(f"Начальный статус {name}: {current_status}")
                        elif prev_status == current_status:
                            self._log.info(f"🔄 {name}: {prev_status} -> {current_status}")
                            self.previous_statuses[user_id] = current_status

                            if current_status == "UserStatusOnline":
                                self._log.info(f"🎉 {name} в онлайне!")
                            elif current_status == "UserStatusOffline":
                                self._log.info(f"😴 {name} вышел из сети.")
                            elif current_status == "UserStatusRecently":
                                self._log.info(f"{name} была недавно")

                            # записываем в базу
                            async with AsyncSessionLocal() as db:
                                is_online = current_status == "UserStatusOnline"
                                await log_user_status(db, self.account.id, user.id, user.username, is_online)

                        await asyncio.sleep(1)  # пауза между запросами к Telegram

                    except Exception as e:
                        self._log.warning(f"⚠️ Ошибка для {user_id}: {e}")
                        await asyncio.sleep(2)

                await asyncio.sleep(self.poll_interval)

            except Exception as e:
                self._log.error(f"💥 Общая ошибка polling-а: {e}")
                await asyncio.sleep(10)

