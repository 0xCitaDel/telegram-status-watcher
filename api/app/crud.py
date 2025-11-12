from sqlalchemy import select
from .models import TelegramAccount, UserStatus
from datetime import datetime

async def get_all_accounts(db):
    result = await db.execute(select(TelegramAccount))
    return result.scalars().all()

async def log_user_status(db, account_id, user_id, username, is_online):
    status = UserStatus(
        account_id=account_id,
        user_id=user_id,
        username=username,
        is_online=is_online,
        changed_at=datetime.utcnow(),
    )
    db.add(status)
    await db.commit()
