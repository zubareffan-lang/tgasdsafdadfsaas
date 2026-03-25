"""
api/routes/channels.py — Channel search, analysis, monitoring (FIXED)
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.auth import get_current_user
from app.db.session import get_db
from app.models import User, TgAccount, Channel
from app.schemas import (
    ChannelAnalyzeRequest, ChannelSearchRequest,
    ChannelOut, ChannelSearchResult, MessageResponse,
)
from app.services.channel_analyzer import analyze_channel, search_channels
from app.services.account_manager import get_or_create_client

# УБРАЛИ prefix="/channels", так как он уже есть в main.py
router = APIRouter(tags=["Channels"])


# ИСПРАВЛЕНО: "" вместо "/", чтобы путь был /api/v1/channels
@router.get("", response_model=list[ChannelOut])
async def list_channels(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Добавляем приведение к str для UUID, если нужно
    result = await db.execute(
        select(Channel).where(Channel.user_id == str(current_user.id))
    )
    return result.scalars().all()


@router.get("/{channel_id}", response_model=ChannelOut)
async def get_channel(
    channel_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == str(current_user.id),
        )
    )
    channel = result.scalar_one_or_none()
    if not channel:
        raise HTTPException(404, "Channel not found")
    return channel


@router.post("/analyze", response_model=ChannelOut)
async def analyze(
    data: ChannelAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    acc_result = await db.execute(
        select(TgAccount).where(
            TgAccount.id == data.account_id,
            TgAccount.user_id == str(current_user.id),
        )
    )
    account = acc_result.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "Account not found")
    if account.status != "active":
        raise HTTPException(400, f"Account is {account.status}, need active")

    channel = await analyze_channel(
        db=db,
        account=account,
        username_or_link=data.channel_username,
        user_id=str(current_user.id),
    )
    if not channel:
        raise HTTPException(400, "Could not analyze channel — it may be private or unavailable")
    return channel


@router.post("/search", response_model=list[ChannelSearchResult])
async def search(
    data: ChannelSearchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    acc_result = await db.execute(
        select(TgAccount).where(
            TgAccount.id == data.account_id,
            TgAccount.user_id == str(current_user.id),
        )
    )
    account = acc_result.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "Account not found")

    client = await get_or_create_client(account)
    results = await search_channels(client, data.query, data.limit)
    return results


@router.patch("/{channel_id}/toggle-monitor", response_model=MessageResponse)
async def toggle_monitor(
    channel_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == str(current_user.id),
        )
    )
    channel = result.scalar_one_or_none()
    if not channel:
        raise HTTPException(404, "Channel not found")

    channel.is_monitored = not channel.is_monitored
    await db.commit()
    state = "enabled" if channel.is_monitored else "disabled"
    return MessageResponse(message=f"Monitoring {state} for {channel.title}")


@router.delete("/{channel_id}", response_model=MessageResponse)
async def delete_channel(
    channel_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.user_id == str(current_user.id),
        )
    )
    channel = result.scalar_one_or_none()
    if not channel:
        raise HTTPException(404, "Channel not found")

    await db.delete(channel)
    await db.commit()
    return MessageResponse(message="Channel removed")