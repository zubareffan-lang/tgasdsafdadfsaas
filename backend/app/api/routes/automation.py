"""
api/routes/automation.py — Automation tasks, scheduled posts, activity logs (Fixed)
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.auth import get_current_user
from app.db.session import get_db
from app.models import User, AutomationTask, ActivityLog, ScheduledPost, TgAccount
from app.schemas import (
    TaskCreate, TaskOut, TaskStatusUpdate,
    ScheduledPostCreate, ScheduledPostOut,
    ActivityLogOut, MessageResponse,
)

router = APIRouter(tags=["Automation"])


# ── Tasks (Задачи) ─────────────────────────────────────────────

@router.get("/tasks", response_model=list[TaskOut])
async def list_tasks(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Ищем задачи через аккаунты, которые принадлежат пользователю
    result = await db.execute(
        select(AutomationTask)
        .join(TgAccount)
        .where(TgAccount.user_id == str(current_user.id))
        .order_by(desc(AutomationTask.created_at))
    )
    return result.scalars().all()


@router.post("/tasks", response_model=TaskOut, status_code=201)
async def create_task(
    data: TaskCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models import TgAccount, Channel

    # Проверяем, что аккаунт принадлежит пользователю
    acc = await db.execute(
        select(TgAccount).where(
            TgAccount.id == data.account_id,
            TgAccount.user_id == str(current_user.id),
        )
    )
    if not acc.scalar_one_or_none():
        raise HTTPException(404, "Account not found or access denied")

    # Проверяем, что канал принадлежит пользователю
    ch = await db.execute(
        select(Channel).where(
            Channel.id == data.channel_id,
            Channel.user_id == str(current_user.id),
        )
    )
    if not ch.scalar_one_or_none():
        raise HTTPException(404, "Channel not found or access denied")

    task = AutomationTask(
        account_id=data.account_id,
        channel_id=data.channel_id,
        task_type=data.task_type,
        persona=data.persona,
        config=data.config.model_dump(exclude_none=True) if hasattr(data.config, 'model_dump') else data.config,
        status="pending",
        next_run=datetime.now(timezone.utc),
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


@router.patch("/tasks/{task_id}/status", response_model=MessageResponse)
async def update_task_status(
    task_id: str,
    data: TaskStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Проверяем доступ через TgAccount
    result = await db.execute(
        select(AutomationTask)
        .join(TgAccount)
        .where(
            AutomationTask.id == task_id,
            TgAccount.user_id == str(current_user.id),
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")

    task.status = data.status
    if data.status == "running":
        task.next_run = datetime.now(timezone.utc)
    await db.commit()
    return MessageResponse(message=f"Task {data.status}")


@router.delete("/tasks/{task_id}", response_model=MessageResponse)
async def delete_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AutomationTask)
        .join(TgAccount)
        .where(
            AutomationTask.id == task_id,
            TgAccount.user_id == str(current_user.id),
        )
    )
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "Task not found")

    await db.delete(task)
    await db.commit()
    return MessageResponse(message="Task deleted")


# ── Activity Logs (Логи) ──────────────────────────────────────────

@router.get("/logs", response_model=list[ActivityLogOut])
async def get_logs(
    limit: int = Query(default=50, ge=1, le=500),
    event_type: str | None = Query(default=None),
    success: bool | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Логи фильтруем через аккаунты пользователя
    stmt = (
        select(ActivityLog)
        .join(TgAccount, ActivityLog.account_id == TgAccount.id)
        .where(TgAccount.user_id == str(current_user.id))
    )
    
    if event_type:
        stmt = stmt.where(ActivityLog.event_type == event_type)
    if success is not None:
        stmt = stmt.where(ActivityLog.success == success)

    stmt = stmt.order_by(desc(ActivityLog.created_at)).limit(limit)

    result = await db.execute(stmt)
    return result.scalars().all()


@router.delete("/logs", response_model=MessageResponse)
async def clear_logs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Удаляем логи только тех аккаунтов, которые принадлежат юзеру
    subquery = select(TgAccount.id).where(TgAccount.user_id == str(current_user.id))
    await db.execute(
        delete(ActivityLog).where(ActivityLog.account_id.in_(subquery))
    )
    await db.commit()
    return MessageResponse(message="Logs cleared")


# ── Scheduled Posts (Отложенные посты) ───────────────────────────

@router.get("/scheduled-posts", response_model=list[ScheduledPostOut])
async def list_scheduled_posts(
    status: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(ScheduledPost)
        .where(ScheduledPost.user_id == str(current_user.id))
        .order_by(desc(ScheduledPost.scheduled_at))
    )
    if status:
        query = query.where(ScheduledPost.status == status)

    result = await db.execute(query)
    return result.scalars().all()


@router.post("/scheduled-posts", response_model=ScheduledPostOut, status_code=201)
async def create_scheduled_post(
    data: ScheduledPostCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if data.scheduled_at <= datetime.now(timezone.utc):
        raise HTTPException(400, "scheduled_at must be in the future")

    post = ScheduledPost(
        user_id=str(current_user.id),
        **data.model_dump(),
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)
    return post


@router.delete("/scheduled-posts/{post_id}", response_model=MessageResponse)
async def cancel_scheduled_post(
    post_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ScheduledPost).where(
            ScheduledPost.id == post_id,
            ScheduledPost.user_id == str(current_user.id),
        )
    )
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(404, "Post not found")
    if post.status == "posted":
        raise HTTPException(400, "Cannot cancel an already-posted message")

    post.status = "cancelled"
    await db.commit()
    return MessageResponse(message="Post cancelled")