"""
services/profile_updater.py

AI-powered profile synchronisation:
  - Generate a new bio via GPT-4o-mini
  - Download and set a new profile photo from a URL
  - Update first_name / last_name
"""
import logging
import os
import tempfile
from typing import Optional

import httpx
from telethon import TelegramClient
from telethon.tl.functions.account import UpdateProfileRequest, UpdateUsernameRequest
from telethon.tl.functions.photos import UploadProfilePhotoRequest, DeletePhotosRequest
from telethon.tl.types import InputPhoto

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.account_manager import get_or_create_client, log_activity
from app.services.ai_content import generate_profile_bio, PersonaType
from app.models import TgAccount

logger = logging.getLogger(__name__)


async def update_profile_bio(
    db: AsyncSession,
    account: TgAccount,
    persona: PersonaType = "friendly",
) -> bool:
    """
    Generate an AI bio and apply it to the Telegram profile.
    Returns True on success.
    """
    client = await get_or_create_client(account)

    new_bio = await generate_profile_bio(
        current_bio=account.bio or "",
        account_name=account.first_name or account.phone,
        persona=persona,
    )
    if not new_bio:
        return False

    try:
        await client(UpdateProfileRequest(about=new_bio))
        account.bio = new_bio
        await db.commit()

        await log_activity(
            db=db,
            user_id=account.user_id,
            account_id=account.id,
            event_type="profile_updated",
            details={"field": "bio", "new_value": new_bio},
        )
        logger.info("Bio updated for account %s", account.phone)
        return True
    except Exception as e:
        logger.error("Bio update failed for %s: %s", account.phone, e)
        await log_activity(
            db=db, user_id=account.user_id, account_id=account.id,
            event_type="error", success=False, error_msg=str(e),
        )
        return False


async def update_profile_name(
    db: AsyncSession,
    account: TgAccount,
    first_name: str,
    last_name: str = "",
) -> bool:
    """Update display name on Telegram."""
    client = await get_or_create_client(account)
    try:
        await client(UpdateProfileRequest(
            first_name=first_name,
            last_name=last_name,
        ))
        account.first_name = first_name
        account.last_name  = last_name
        await db.commit()

        await log_activity(
            db=db, user_id=account.user_id, account_id=account.id,
            event_type="profile_updated",
            details={"field": "name", "first_name": first_name, "last_name": last_name},
        )
        return True
    except Exception as e:
        logger.error("Name update failed: %s", e)
        return False


async def update_profile_photo(
    db: AsyncSession,
    account: TgAccount,
    photo_url: str,
) -> bool:
    """
    Download image from photo_url and set it as the Telegram profile photo.
    """
    client = await get_or_create_client(account)

    try:
        async with httpx.AsyncClient(timeout=30) as http:
            resp = await http.get(photo_url)
            resp.raise_for_status()
            image_bytes = resp.content

        # Write to temp file — Telethon needs a file path or bytes
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            f.write(image_bytes)
            tmp_path = f.name

        try:
            uploaded = await client.upload_file(tmp_path)
            await client(UploadProfilePhotoRequest(file=uploaded))
        finally:
            os.unlink(tmp_path)

        account.avatar_url = photo_url
        await db.commit()

        await log_activity(
            db=db, user_id=account.user_id, account_id=account.id,
            event_type="profile_updated",
            details={"field": "avatar", "url": photo_url},
        )
        logger.info("Avatar updated for account %s", account.phone)
        return True

    except Exception as e:
        logger.error("Avatar update failed for %s: %s", account.phone, e)
        await log_activity(
            db=db, user_id=account.user_id, account_id=account.id,
            event_type="error", success=False, error_msg=str(e),
        )
        return False
