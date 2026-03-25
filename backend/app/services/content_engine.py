"""
services/content_engine.py

Content Interaction Engine:
  - Monitors selected channels for new messages
  - Generates AI comments (per persona) and sends them
  - Adds reactions to posts
  - Detects admin replies (stops automation)
  - Handles delayed self-edit of sent messages
"""
import asyncio
import logging
import random
from datetime import datetime, timezone
from typing import Optional

from telethon import TelegramClient, events
from telethon.errors import (
    FloodWaitError, ChatWriteForbiddenError,
    UserBannedInChannelError, SlowModeWaitError,
    MessageIdInvalidError
)
from telethon.tl.functions.messages import SendReactionRequest
from telethon.tl.types import ReactionEmoji, Message

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.account_manager import (
    get_or_create_client, natural_delay, log_activity
)
from app.services.ai_content import generate_comment
from app.models import AutomationTask, TgAccount, Channel
from app.core.config import settings

logger = logging.getLogger(__name__)

# Emoji pool for reactions (positive/neutral)
REACTION_POOL = ["👍", "🔥", "❤️", "🎉", "👏", "💯", "🤔", "😮"]

# ─── Admin-reply detection ───────────────────────────────────

ADMIN_KEYWORDS = [
    "бот", "bot", "спам", "spam", "заблокирован",
    "предупреждение", "banned", "warning", "стоп", "stop"
]


def _looks_like_admin_stop(text: str) -> bool:
    low = text.lower()
    return any(kw in low for kw in ADMIN_KEYWORDS)


# ─── Reaction helper ─────────────────────────────────────────

async def add_reaction(
    client: TelegramClient,
    channel_entity,
    message_id: int,
    emoji: Optional[str] = None,
) -> bool:
    """Send an emoji reaction to a channel post."""
    chosen = emoji or random.choice(REACTION_POOL)
    try:
        await client(SendReactionRequest(
            peer=channel_entity,
            msg_id=message_id,
            reaction=[ReactionEmoji(emoticon=chosen)]
        ))
        return True
    except FloodWaitError as e:
        logger.warning("FloodWait %ss adding reaction", e.seconds)
        await asyncio.sleep(e.seconds + 2)
    except Exception as e:
        logger.error("Reaction failed: %s", e)
    return False


# ─── Comment sender ──────────────────────────────────────────

async def send_comment(
    client: TelegramClient,
    channel_entity,
    message: Message,
    comment_text: str,
    task: AutomationTask,
    db: AsyncSession,
) -> Optional[int]:
    """
    Simulate typing, then send a comment reply to a post.
    Returns the sent message ID or None on failure.
    """
    try:
        # Simulate "typing…"
        async with client.action(channel_entity, "typing"):
            typing_time = random.uniform(2.0, min(5.0, len(comment_text) * 0.04))
            await asyncio.sleep(typing_time)

        sent = await client.send_message(
            entity=channel_entity,
            message=comment_text,
            comment_to=message.id,
        )
        sent_id = sent.id

        await log_activity(
            db=db,
            user_id=task.user_id,
            account_id=task.account_id,
            task_id=task.id,
            channel_id=task.channel_id,
            event_type="comment_sent",
            message_id=sent_id,
            details={"post_id": message.id, "text": comment_text[:100]},
        )

        # Schedule delayed self-edit if configured
        edit_delay = task.config.get("edit_after_seconds")
        if edit_delay and isinstance(edit_delay, int):
            asyncio.create_task(
                _delayed_edit(client, channel_entity, sent_id, comment_text, edit_delay, db, task)
            )

        return sent_id

    except ChatWriteForbiddenError:
        logger.warning("Comments disabled in channel for account %s", task.account_id)
    except UserBannedInChannelError:
        logger.warning("Account %s is banned in channel", task.account_id)
    except SlowModeWaitError as e:
        logger.info("SlowMode: waiting %ss", e.seconds)
        await asyncio.sleep(e.seconds)
    except FloodWaitError as e:
        logger.warning("FloodWait %ss on comment", e.seconds)
        await asyncio.sleep(min(e.seconds + 5, 3600))
    except Exception as e:
        logger.error("send_comment failed: %s", e)
        await log_activity(
            db=db, user_id=task.user_id, account_id=task.account_id,
            task_id=task.id, event_type="error",
            success=False, error_msg=str(e),
        )
    return None


# ─── Delayed edit ─────────────────────────────────────────────

async def _delayed_edit(
    client: TelegramClient,
    channel_entity,
    message_id: int,
    original_text: str,
    delay_seconds: int,
    db: AsyncSession,
    task: AutomationTask,
):
    await asyncio.sleep(delay_seconds)
    # Append a light postscript to the original
    edited_text = original_text + "\n\n[ред.]"
    try:
        await client.edit_message(channel_entity, message_id, edited_text)
        await log_activity(
            db=db, user_id=task.user_id, account_id=task.account_id,
            task_id=task.id, event_type="message_edited", message_id=message_id,
        )
    except MessageIdInvalidError:
        pass  # already deleted
    except Exception as e:
        logger.error("Delayed edit failed: %s", e)


# ─── Channel Monitor ─────────────────────────────────────────

class ChannelMonitor:
    """
    Subscribes to new posts in a Telegram channel using Telethon event handlers.
    Processes each post according to the automation task config.
    """

    def __init__(
        self,
        client: TelegramClient,
        account: TgAccount,
        channel: Channel,
        task: AutomationTask,
        db: AsyncSession,
    ):
        self.client  = client
        self.account = account
        self.channel = channel
        self.task    = task
        self.db      = db
        self._running = False
        self._daily_comment_count = 0
        self._daily_reaction_count = 0

    async def start(self):
        self._running = True
        entity = await self.client.get_entity(
            self.channel.username or self.channel.tg_id
        )

        @self.client.on(events.NewMessage(chats=entity))
        async def handler(event: events.NewMessage.Event):
            if not self._running:
                return
            await self._handle_message(event.message, entity)

        logger.info(
            "Monitor started: account=%s channel=%s",
            self.account.phone, self.channel.username
        )

    async def stop(self):
        self._running = False

    async def _handle_message(self, message: Message, entity):
        if not message.text:
            return

        # ── Admin-reply detection ──────────────────────────
        if message.reply_to and _looks_like_admin_stop(message.text or ""):
            logger.warning(
                "Admin-like message detected in %s — pausing task %s",
                self.channel.username, self.task.id
            )
            await self.stop()
            return

        config = self.task.config
        await natural_delay()

        # ── Reaction ──────────────────────────────────────
        if config.get("auto_react") and self._daily_reaction_count < settings.MAX_DAILY_REACTIONS:
            ok = await add_reaction(self.client, entity, message.id)
            if ok:
                self._daily_reaction_count += 1

        # ── Comment ───────────────────────────────────────
        if config.get("auto_comment") and self._daily_comment_count < settings.MAX_DAILY_COMMENTS:
            comment = await generate_comment(
                post_text=message.text,
                channel_title=self.channel.title or "",
                persona=self.task.persona,
                language=self.channel.language or "ru",
            )
            if comment:
                await natural_delay(2, 6)
                sent_id = await send_comment(
                    self.client, entity, message, comment, self.task, self.db
                )
                if sent_id:
                    self._daily_comment_count += 1
