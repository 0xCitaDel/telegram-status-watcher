import asyncio
import logging
from .database import engine, Base, AsyncSessionLocal
from .crud import get_all_accounts
from .account_worker import AccountWorker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.FileHandler("app.log", encoding="utf-8"), logging.StreamHandler()],
)

log = logging.getLogger("telethon_watcher")

async def amain():
    async with AsyncSessionLocal() as db:
        accounts = await get_all_accounts(db)

    if not accounts:
        print("⚠️ Нет аккаунтов в БД.")
        return

    print(accounts)

    workers = [AccountWorker(acc) for acc in accounts]

    for w in workers:
        await w.start()

    tasks = [asyncio.create_task(w.run_forever()) for w in workers]

    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        pass
    finally:
        for w in workers:
            await w.stop()

def main():
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        print("🛑 Остановлено пользователем")

if __name__ == "__main__":
    main()
