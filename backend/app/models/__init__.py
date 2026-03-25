import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, ForeignKey, TIMESTAMP, Text, BigInteger, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

def gen_uuid():
    return str(uuid.uuid4())

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String, nullable=False)
    full_name: Mapped[Optional[str]] = mapped_column(String)
    plan: Mapped[str] = mapped_column(String, default="free")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # AI настройки (уже есть в твоей БД, теперь есть и в коде)
    openai_api_key: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    ai_model: Mapped[str] = mapped_column(String, default="gpt-4o-mini")
    
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Связи
    accounts: Mapped[list["TgAccount"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    channels: Mapped[list["Channel"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    proxies: Mapped[list["Proxy"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    scheduled_posts: Mapped[list["ScheduledPost"]] = relationship(back_populates="user", cascade="all, delete-orphan")

class TgAccount(Base):
    __tablename__ = "tg_accounts"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"))
    phone: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    api_id: Mapped[int] = mapped_column(Integer)
    api_hash: Mapped[str] = mapped_column(String)
    session_string: Mapped[str] = mapped_column(Text)
    
    proxy_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("proxies.id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String, default="offline") # online, offline, banned
    
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="accounts")
    tasks: Mapped[list["AutomationTask"]] = relationship(back_populates="account", cascade="all, delete-orphan")
    logs: Mapped[list["ActivityLog"]] = relationship(back_populates="account", cascade="all, delete-orphan")

class AutomationTask(Base):
    __tablename__ = "automation_tasks"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    # Поле user_id для быстрой фильтрации (добавляем в код)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    account_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("tg_accounts.id", ondelete="CASCADE"))
    channel_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("channels.id", ondelete="SET NULL"))
    
    task_type: Mapped[str] = mapped_column(String)
    persona: Mapped[str] = mapped_column(String, default="friendly")
    config: Mapped[dict] = mapped_column(JSONB, default={})
    status: Mapped[str] = mapped_column(String, default="pending")
    
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    account: Mapped["TgAccount"] = relationship(back_populates="tasks")

class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    # Поле user_id для быстрой фильтрации (добавляем в код)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    account_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("tg_accounts.id", ondelete="SET NULL"))
    task_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("automation_tasks.id", ondelete="SET NULL"))
    
    event_type: Mapped[str] = mapped_column(String)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_msg: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    account: Mapped[Optional["TgAccount"]] = relationship(back_populates="logs")

class ScheduledPost(Base):
    __tablename__ = "scheduled_posts"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"))
    account_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("tg_accounts.id", ondelete="CASCADE"))
    channel_id: Mapped[str] = mapped_column(String)
    
    content: Mapped[str] = mapped_column(Text)
    scheduled_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True))
    status: Mapped[str] = mapped_column(String, default="pending") # pending, posted, failed
    
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="scheduled_posts")

class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"))
    tg_id: Mapped[Optional[int]] = mapped_column(BigInteger)
    username: Mapped[Optional[str]] = mapped_column(String)
    title: Mapped[Optional[str]] = mapped_column(String)
    
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="channels")

class Proxy(Base):
    __tablename__ = "proxies"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    user_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"))
    host: Mapped[str] = mapped_column(String)
    port: Mapped[int] = mapped_column(Integer)
    
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="proxies")