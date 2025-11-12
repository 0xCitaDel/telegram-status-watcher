from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime
from .database import Base

import sqlalchemy as sa


class TelegramAccount(Base):
    __tablename__ = "telegram_accounts"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    api_id = Column(Integer, nullable=False)
    api_hash = Column(String, nullable=False)
    phone = Column(String, unique=True, nullable=False)
    session_string = Column(String, nullable=True)
    is_authorized = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    workers = relationship("UserStatus", back_populates="account")


class TrackedUser(Base):
    __tablename__ = "tracked_users"
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, nullable=False)            # ID пользователя в Telegram
    username = Column(String, nullable=True)                 # username (необязательно)
    note = Column(String, nullable=True)                     # произвольная метка
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("telegram_id", name="uq_tracked_telegram_id"),)


class StatusLog(Base):
    __tablename__ = "status_logs"
    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("telegram_accounts.id", ondelete="SET NULL"), nullable=True)
    tracked_user_id = Column(Integer, ForeignKey("tracked_users.id", ondelete="CASCADE"), nullable=False)
    user_telegram_id = Column(Integer, nullable=False)
    username = Column(String, nullable=True)
    status = Column(String, nullable=False)  # "online"/"offline"/"other"
    timestamp = Column(DateTime, default=datetime.utcnow)


class UserStatus(Base):
    __tablename__ = "user_statuses"

    id = Column(Integer, primary_key=True)
    account_id = Column(Integer, ForeignKey("telegram_accounts.id"))
    user_id = Column(Integer, nullable=False)
    username = Column(String, nullable=True)
    is_online = Column(Boolean)
    changed_at = Column(DateTime, default=datetime.utcnow)

    account = relationship("TelegramAccount", back_populates="workers")


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(
        sa.String(50)
    )
    session: Mapped[str] = mapped_column(
        sa.String(255)
    )
    api_id: Mapped[int] = mapped_column(
        sa.Integer
    )
    api_hash: Mapped[str] = mapped_column(
        sa.String(128)
    )

    def __repr__(self):
        return f"<Account name={self.name}>"
