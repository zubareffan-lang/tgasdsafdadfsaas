"""
services/channel_analyzer.py

Channel discovery, stats collection, and AI scoring.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

from telethon import TelegramClient
from telethon.tl.types import Channel as TLChannel, ChatFull
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.errors import ChannelPrivateError, UsernameNotOccupiedError

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import Channel, TgAccount
from app.services.ai_content import score_channel
from app.services.account_manager import get_or_create_client

logger = logging.getLogger(__name__)


async def analyze_channel(
    db: AsyncSession,
    account: TgAccount,
    username_or_link: str,
    user_id: str,
) -> Optional[Channel]:
    """
    Fetch channel metadata via Telethon, compute engagement,
    run AI scoring, and upsert into the DB.
    """
    client = await get_or_create_client(account)

    # Normalise input
    username = username_or_link.lstrip("@").replace("https://t.me/", "")

    try:
        entity: TLChannel = await client.get_entity(username)
        full: ChatFull = await client(GetFullChannelRequest(entity))
    except (ChannelPrivateError, UsernameNotOccupiedError) as e:
        logger.warning("Cannot access channel %s: %s", username, e)
        return None
    except Exception as e:
        logger.error("Channel fetch error: %s", e)
        return None

    full_chat = full.full_chat
    member_count = getattr(full_chat, "participants_count", 0) or 0

    # Collect recent posts for engagement calculation
    avg_views = 0
    avg_reactions = 0
    post_count = 0
    total_views = 0
    total_reacts = 0

    async for msg in client.iter_messages(entity, limit=20):
        if msg.text:
            post_count += 1
            total_views  += getattr(msg, "views", 0) or 0
            reactions = msg.reactions
            if reactions:
                for r in reactions.results:
                    total_reacts += r.count

    if post_count:
        avg_views     = total_views  // post_count
        avg_reactions = total_reacts // post_count

    # Estimate post frequency (posts per day) — rough from last 20 posts
    post_frequency = 0.0
    msgs = [m async for m in client.iter_messages(entity, limit=20) if m.text]
    if len(msgs) >= 2:
        span = (msgs[0].date - msgs[-1].date).total_seconds()
        if span > 0:
            post_frequency = round(len(msgs) / (span / 86400), 2)

    engagement_rate = round(avg_views / max(member_count, 1) * 100, 2)

    ai_score = await score_channel(
        title=entity.title or "",
        description=getattr(full_chat, "about", "") or "",
        member_count=member_count,
        avg_views=avg_views,
        post_frequency=post_frequency,
    )

    # Upsert channel
    result = await db.execute(
        select(Channel).where(Channel.user_id == user_id, Channel.tg_id == entity.id)
    )
    channel = result.scalar_one_or_none()

    if not channel:
        channel = Channel(user_id=user_id, tg_id=entity.id)
        db.add(channel)

    channel.username        = username
    channel.title           = entity.title
    channel.description     = getattr(full_chat, "about", "")
    channel.member_count    = member_count
    channel.avg_views       = avg_views
    channel.avg_reactions   = avg_reactions
    channel.post_frequency  = post_frequency
    channel.engagement_rate = engagement_rate
    channel.ai_score        = ai_score
    channel.last_analyzed   = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(channel)
    logger.info("Channel analyzed: %s score=%.1f", username, ai_score)
    return channel


async def search_channels(
    client: TelegramClient,
    query: str,
    limit: int = 20,
) -> list[dict]:
    """
    Search public channels by keyword using Telethon.
    Returns lightweight dicts for quick display.
    """
    from telethon.tl.functions.contacts import SearchRequest
    from telethon.tl.types import InputPeerEmpty

    try:
        result = await client(SearchRequest(q=query, limit=limit))
        channels = []
        for chat in result.chats:
            if hasattr(chat, "broadcast") and chat.broadcast:
                channels.append({
                    "tg_id":    chat.id,
                    "username": getattr(chat, "username", ""),
                    "title":    chat.title,
                    "members":  getattr(chat, "participants_count", 0),
                })
        return channels
    except Exception as e:
        logger.error("Channel search error: %s", e)
        return []
