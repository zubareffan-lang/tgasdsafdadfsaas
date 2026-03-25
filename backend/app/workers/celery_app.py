"""
workers/celery_app.py + task definitions

Celery workers for:
  - Scheduled posts
  - Batch channel analysis
  - Account health checks
  - Content interaction jobs
"""
import asyncio
import logging
from datetime import datetime, timezone
from functools import wraps

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

logger = logging.getLogger(__name__)

# ─── Celery app ───────────────────────────────────────────────
celery_app = Celery(
    "tgsaas",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    beat_schedule={
        # Health-check all accounts every 30 min
        "health-check-accounts": {
            "task": "workers.tasks.health_check_all_accounts",
            "schedule": crontab(minute="*/30"),
        },
        # Dispatch scheduled posts every minute
        "dispatch-scheduled-posts": {
            "task": "workers.tasks.dispatch_scheduled_posts",
            "schedule": crontab(minute="*"),
        },
        # Re-run pending automation tasks
        "run-automation-tasks": {
            "task": "workers.tasks.run_pending_automation_tasks",
            "schedule": crontab(minute="*/5"),
        },
    },
)


def run_async(coro_func):
    """Decorator to run an async function inside a Celery task."""
    @wraps(coro_func)
    def wrapper(*args, **kwargs):
        return asyncio.get_event_loop().run_until_complete(coro_func(*args, **kwargs))
    return wrapper


# ─── DB helper ────────────────────────────────────────────────
async def _get_db():
    from app.db.session import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        return session


# ─── Task: Health check ───────────────────────────────────────
@celery_app.task(name="workers.tasks.health_check_all_accounts", bind=True, max_retries=2)
@run_async
async def health_check_all_accounts(self):
    from app.db.session import AsyncSessionLocal
    from app.models import User
    from app.services.account_manager import health_check_all
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User).where(User.is_active == True))
        users = result.scalars().all()
        for user in users:
            try:
                await health_check_all(db, str(user.id))
            except Exception as e:
                logger.error("Health check failed for user %s: %s", user.id, e)
    logger.info("Health check completed for %d users", len(users))


# ─── Task: Dispatch scheduled posts ──────────────────────────
@celery_app.task(name="workers.tasks.dispatch_scheduled_posts", bind=True)
@run_async
async def dispatch_scheduled_posts(self):
    from app.db.session import AsyncSessionLocal
    from app.models import ScheduledPost, TgAccount, Channel
    from app.services.account_manager import get_or_create_client
    from sqlalchemy import select, update

    async with AsyncSessionLocal() as db:
        now = datetime.now(timezone.utc)
        result = await db.execute(
            select(ScheduledPost).where(
                ScheduledPost.status == "scheduled",
                ScheduledPost.scheduled_at <= now,
            ).limit(50)
        )
        posts = result.scalars().all()

        for post in posts:
            try:
                acc_res = await db.execute(
                    select(TgAccount).where(TgAccount.id == post.account_id)
                )
                account = acc_res.scalar_one_or_none()
                if not account or account.status != "active":
                    continue

                ch_res = await db.execute(
                    select(Channel).where(Channel.id == post.channel_id)
                )
                channel = ch_res.scalar_one_or_none()
                if not channel:
                    continue

                client = await get_or_create_client(account)
                entity = await client.get_entity(channel.username or channel.tg_id)
                sent = await client.send_message(entity, post.content)

                post.status       = "posted"
                post.posted_at    = datetime.now(timezone.utc)
                post.tg_message_id = sent.id

                # Schedule auto-edit if requested
                if post.auto_edit_at and post.edit_content:
                    celery_app.send_task(
                        "workers.tasks.auto_edit_post",
                        args=[str(post.id)],
                        eta=post.auto_edit_at,
                    )

                logger.info("Scheduled post %s sent to %s", post.id, channel.username)

            except Exception as e:
                post.status = "failed"
                logger.error("Failed to send scheduled post %s: %s", post.id, e)

        await db.commit()


# ─── Task: Auto-edit a post ───────────────────────────────────
@celery_app.task(name="workers.tasks.auto_edit_post", bind=True, max_retries=3)
@run_async
async def auto_edit_post(self, post_id: str):
    from app.db.session import AsyncSessionLocal
    from app.models import ScheduledPost, TgAccount, Channel
    from app.services.account_manager import get_or_create_client
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        res = await db.execute(select(ScheduledPost).where(ScheduledPost.id == post_id))
        post = res.scalar_one_or_none()
        if not post or not post.tg_message_id or not post.edit_content:
            return

        acc_res = await db.execute(select(TgAccount).where(TgAccount.id == post.account_id))
        account = acc_res.scalar_one_or_none()
        ch_res  = await db.execute(select(Channel).where(Channel.id == post.channel_id))
        channel = ch_res.scalar_one_or_none()

        if not account or not channel:
            return

        try:
            client = await get_or_create_client(account)
            entity = await client.get_entity(channel.username or channel.tg_id)
            await client.edit_message(entity, post.tg_message_id, post.edit_content)
            logger.info("Auto-edited post %s", post_id)
        except Exception as e:
            logger.error("Auto-edit failed for post %s: %s", post_id, e)
            raise self.retry(exc=e, countdown=60)

        await db.commit()


# ─── Task: Run pending automation tasks ──────────────────────
@celery_app.task(name="workers.tasks.run_pending_automation_tasks", bind=True)
@run_async
async def run_pending_automation_tasks(self):
    from app.db.session import AsyncSessionLocal
    from app.models import AutomationTask, TgAccount, Channel
    from app.services.account_manager import get_or_create_client
    from app.services.content_engine import ChannelMonitor
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        now = datetime.now(timezone.utc)
        res = await db.execute(
            select(AutomationTask).where(
                AutomationTask.status == "running",
                AutomationTask.next_run <= now,
            ).limit(20)
        )
        tasks = res.scalars().all()

        for task in tasks:
            try:
                acc_res = await db.execute(
                    select(TgAccount).where(TgAccount.id == task.account_id)
                )
                account = acc_res.scalar_one_or_none()
                if not account or account.status != "active":
                    continue

                ch_res = await db.execute(
                    select(Channel).where(Channel.id == task.channel_id)
                )
                channel = ch_res.scalar_one_or_none()
                if not channel:
                    continue

                client = await get_or_create_client(account)
                monitor = ChannelMonitor(client, account, channel, task, db)
                await monitor.start()

                task.last_run  = now
                task.run_count += 1

            except Exception as e:
                logger.error("Task %s failed: %s", task.id, e)

        await db.commit()
