"""
services/account_manager.py

Manages Telegram client sessions using Telethon.
Handles: session import, proxy binding, connection pooling,
         health checks, flood-wait tracking.
"""
import asyncio
import logging
import os
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from telethon import TelegramClient
from telethon.errors import (
    FloodWaitError, AuthKeyError, SessionPasswordNeededError,
    PhoneNumberBannedError, UserDeactivatedBanError
)
from telethon.sessions import StringSession
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from app.models import TgAccount, ActivityLog
from app.core.config import settings

logger = logging.getLogger(__name__)

# ─── In-memory client pool ──────────────────────────────────
_client_pool: dict[str, TelegramClient] = {}
_pool_lock = asyncio.Lock()


def _build_proxy(proxy) -> Optional[tuple]:
    """Convert DB proxy row to Telethon proxy tuple."""
    if not proxy or not proxy.is_active:
        return None
    return (proxy.protocol, proxy.host, proxy.port, proxy.username, proxy.password)


async def get_or_create_client(account: TgAccount) -> TelegramClient:
    """
    Return a connected TelegramClient from the pool,
    creating and connecting one if it doesn't exist.
    """
    async with _pool_lock:
        if account.id in _client_pool:
            client = _client_pool[account.id]
            if client.is_connected():
                return client
            _client_pool.pop(account.id, None)

        # Build session
        if account.session_string:
            session = StringSession(account.session_string)
        elif account.session_file:
            session_path = Path(settings.SESSION_DIR) / account.session_file
            session = str(session_path)
        else:
            raise ValueError(f"Account {account.id} has no session")

        proxy = _build_proxy(account.proxy)

        client = TelegramClient(
            session,
            api_id=account.api_id,
            api_hash=account.api_hash,
            proxy=proxy,
            device_model="Samsung Galaxy S23",
            system_version="Android 13",
            app_version="9.6.2",
            lang_code="ru",
            system_lang_code="ru-RU",
        )
        await client.connect()
        _client_pool[account.id] = client
        logger.info("Client connected for account %s (%s)", account.id, account.phone)
        return client


async def disconnect_client(account_id: str):
    async with _pool_lock:
        client = _client_pool.pop(account_id, None)
        if client:
            await client.disconnect()
            logger.info("Client disconnected for account %s", account_id)


# ─── Account CRUD helpers ────────────────────────────────────

async def import_session_string(
    db: AsyncSession,
    user_id: str,
    phone: str,
    api_id: int,
    api_hash: str,
    session_string: str,
    proxy_id: Optional[str] = None,
) -> TgAccount:
    """
    Import a Telethon StringSession and persist the account.
    Verifies the session is valid before saving.
    """
    account = TgAccount(
        user_id=user_id,
        phone=phone,
        api_id=api_id,
        api_hash=api_hash,
        session_string=session_string,
        proxy_id=proxy_id,
        status="inactive",
    )
    db.add(account)
    await db.flush()  # get the ID

    # Verify session
    try:
        client = await get_or_create_client(account)
        me = await client.get_me()
        if me:
            account.username   = me.username
            account.first_name = me.first_name
            account.last_name  = me.last_name
            account.status     = "active"
            account.last_seen  = datetime.now(timezone.utc)
    except (AuthKeyError, UserDeactivatedBanError, PhoneNumberBannedError) as e:
        account.status = "banned"
        logger.warning("Session invalid for %s: %s", phone, e)
    except Exception as e:
        account.status = "inactive"
        logger.error("Session check failed for %s: %s", phone, e)

    await db.commit()
    await db.refresh(account)
    return account


async def get_active_accounts(db: AsyncSession, user_id: str) -> list[TgAccount]:
    result = await db.execute(
        select(TgAccount).where(
            TgAccount.user_id == user_id,
            TgAccount.status == "active"
        )
    )
    return list(result.scalars().all())


async def health_check_all(db: AsyncSession, user_id: str):
    """
    Run a lightweight health check on every account.
    Updates status and last_seen in DB.
    """
    result = await db.execute(
        select(TgAccount).where(TgAccount.user_id == user_id)
    )
    accounts = list(result.scalars().all())

    for account in accounts:
        # Skip if flood-wait hasn't expired
        if account.flood_wait_until and account.flood_wait_until > datetime.now(timezone.utc):
            continue

        try:
            client = await get_or_create_client(account)
            me = await client.get_me()
            account.status    = "active" if me else "inactive"
            account.last_seen = datetime.now(timezone.utc)
        except FloodWaitError as e:
            account.status = "flood_wait"
            account.flood_wait_until = datetime.fromtimestamp(
                datetime.now(timezone.utc).timestamp() + e.seconds, tz=timezone.utc
            )
            logger.warning("FloodWait %ss on account %s", e.seconds, account.phone)
        except (AuthKeyError, UserDeactivatedBanError, PhoneNumberBannedError):
            account.status = "banned"
            await disconnect_client(account.id)
        except Exception as e:
            account.status = "inactive"
            logger.error("Health check failed for %s: %s", account.phone, e)

    await db.commit()
    return accounts


async def natural_delay(min_s: float = None, max_s: float = None):
    """Randomised delay to simulate human-like pacing."""
    lo = min_s or settings.MIN_ACTION_DELAY
    hi = max_s or settings.MAX_ACTION_DELAY
    delay = random.uniform(lo, hi)
    await asyncio.sleep(delay)


async def log_activity(
    db: AsyncSession,
    user_id: str,
    event_type: str,
    account_id: Optional[str] = None,
    task_id: Optional[str] = None,
    channel_id: Optional[str] = None,
    message_id: Optional[int] = None,
    details: Optional[dict] = None,
    success: bool = True,
    error_msg: Optional[str] = None,
):
    log = ActivityLog(
        user_id=user_id,
        account_id=account_id,
        task_id=task_id,
        channel_id=channel_id,
        event_type=event_type,
        message_id=message_id,
        details=details or {},
        success=success,
        error_msg=error_msg,
    )
    db.add(log)
    await db.commit()
