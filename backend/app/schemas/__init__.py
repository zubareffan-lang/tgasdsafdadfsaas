"""
schemas/ — Pydantic v2 schemas for API request/response validation
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, EmailStr, Field


# ══════════════════════════════════════════════════════════════
# Auth
# ══════════════════════════════════════════════════════════════
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Optional[str] = None

class UserOut(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    plan: str
    is_active: bool
    created_at: datetime
    # Поля для хранения ключей AI и модели
    openai_api_key: Optional[str] = None
    ai_model: Optional[str] = None

    model_config = {"from_attributes": True}

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    openai_api_key: Optional[str] = None
    ai_model: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8)

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# ══════════════════════════════════════════════════════════════
# Proxies
# ══════════════════════════════════════════════════════════════
class ProxyCreate(BaseModel):
    label: Optional[str] = None
    protocol: str = "socks5"
    host: str
    port: int = Field(ge=1, le=65535)
    username: Optional[str] = None
    password: Optional[str] = None

class ProxyOut(BaseModel):
    id: str
    label: Optional[str] = None
    protocol: str
    host: str
    port: int
    is_active: bool
    latency_ms: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════
# TgAccounts
# ══════════════════════════════════════════════════════════════
class ImportSessionRequest(BaseModel):
    phone: str
    api_id: int
    api_hash: str
    session_string: str
    proxy_id: Optional[str] = None


class AccountOut(BaseModel):
    id: str
    phone: str
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    status: str
    last_seen: Optional[datetime] = None
    proxy_id: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ProfileUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    persona: str = "friendly"


# ══════════════════════════════════════════════════════════════
# Channels
# ══════════════════════════════════════════════════════════════
class ChannelAnalyzeRequest(BaseModel):
    account_id: str
    channel_username: str


class ChannelSearchRequest(BaseModel):
    account_id: str
    query: str
    limit: int = Field(default=20, ge=1, le=100)


class ChannelOut(BaseModel):
    id: str
    tg_id: Optional[int] = None
    username: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    member_count: Optional[int] = None
    avg_views: Optional[int] = None
    avg_reactions: Optional[int] = None
    post_frequency: Optional[float] = None
    engagement_rate: Optional[float] = None
    ai_score: Optional[float] = None
    category: Optional[str] = None
    language: str = "ru"
    is_monitored: bool = False
    last_analyzed: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ChannelSearchResult(BaseModel):
    tg_id: int
    username: str
    title: str
    members: int


# ══════════════════════════════════════════════════════════════
# Automation Tasks
# ══════════════════════════════════════════════════════════════
class TaskConfig(BaseModel):
    auto_comment: bool = True
    auto_react: bool = True
    edit_after_seconds: Optional[int] = None
    min_delay: Optional[float] = None
    max_delay: Optional[float] = None


class TaskCreate(BaseModel):
    account_id: str
    channel_id: str
    task_type: str
    persona: str = "friendly"
    config: TaskConfig = TaskConfig()


class TaskOut(BaseModel):
    id: str
    account_id: str
    channel_id: Optional[str] = None
    task_type: str
    persona: str
    config: dict
    status: str
    next_run: Optional[datetime] = None
    last_run: Optional[datetime] = None
    run_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskStatusUpdate(BaseModel):
    status: str = Field(pattern="^(running|paused|stopped)$")


# ══════════════════════════════════════════════════════════════
# Scheduled Posts
# ══════════════════════════════════════════════════════════════
class ScheduledPostCreate(BaseModel):
    account_id: str
    channel_id: str
    content: str = Field(min_length=1, max_length=4096)
    scheduled_at: datetime
    media_urls: Optional[list[str]] = None
    auto_edit_at: Optional[datetime] = None
    edit_content: Optional[str] = None


class ScheduledPostOut(BaseModel):
    id: str
    account_id: str
    channel_id: str
    content: str
    scheduled_at: datetime
    posted_at: Optional[datetime] = None
    tg_message_id: Optional[int] = None
    status: str
    auto_edit_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════
# Activity Logs
# ══════════════════════════════════════════════════════════════
class ActivityLogOut(BaseModel):
    id: str
    account_id: Optional[str] = None
    task_id: Optional[str] = None
    channel_id: Optional[str] = None
    event_type: str
    message_id: Optional[int] = None
    details: Optional[dict[str, Any]] = None
    success: bool
    error_msg: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════
# Generic responses
# ══════════════════════════════════════════════════════════════
class MessageResponse(BaseModel):
    message: str


class IDResponse(BaseModel):
    id: str


class CountResponse(BaseModel):
    count: int