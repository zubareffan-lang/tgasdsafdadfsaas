from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.api.routes.auth import get_current_user
from app.db.session import get_db
from app.models import User, TgAccount, Proxy
from app.schemas import (
    ImportSessionRequest, AccountOut,
    ProxyCreate, ProxyOut, MessageResponse,
)
# Добавляем импорт функций проверки и отключения
from app.services.account_manager import (
    import_session_string, 
    health_check_all, 
    disconnect_client
)

logger = logging.getLogger("api")

# ПРЕФИКС ПУСТОЙ (Берется из main.py: /api/v1/accounts)
router = APIRouter(tags=["Accounts"])

# --- РАБОТА С АККАУНТАМИ ---

@router.get("", response_model=list[AccountOut])
async def list_accounts(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TgAccount).where(TgAccount.user_id == str(current_user.id)))
    return result.scalars().all()

@router.post("/import-session", response_model=AccountOut, status_code=201)
async def import_session(data: ImportSessionRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        return await import_session_string(
            db=db, user_id=str(current_user.id), phone=data.phone,
            api_id=data.api_id, api_hash=data.api_hash,
            session_string=data.session_string, proxy_id=data.proxy_id
        )
    except Exception as e:
        logger.error(f"Import failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))

# НОВОЕ: Метод удаления аккаунта (исправляет твой AxiosError 404)
@router.delete("/{account_id}", response_model=MessageResponse)
async def delete_account(
    account_id: str, 
    current_user: User = Depends(get_current_user), 
    db: AsyncSession = Depends(get_db)
):
    # Проверяем, существует ли аккаунт и принадлежит ли он пользователю
    result = await db.execute(
        select(TgAccount).where(
            TgAccount.id == account_id, 
            TgAccount.user_id == str(current_user.id)
        )
    )
    account = result.scalar_one_or_none()
    
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    # Отключаем активную сессию в памяти, чтобы не занимать ресурсы
    await disconnect_client(account_id)

    # Удаляем из базы
    await db.delete(account)
    await db.commit()
    
    return MessageResponse(message="Account deleted successfully")

# НОВОЕ: Проверка статуса всех аккаунтов (Health Check)
@router.post("/health-check", response_model=MessageResponse)
async def run_health_check(
    current_user: User = Depends(get_current_user), 
    db: AsyncSession = Depends(get_db)
):
    try:
        # Вызываем метод из твоего account_manager.py
        await health_check_all(db, str(current_user.id))
        return MessageResponse(message="Health check completed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

# --- РАБОТА С ПРОКСИ ---

@router.get("/proxies", response_model=list[ProxyOut])
async def list_proxies(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Proxy).where(Proxy.user_id == str(current_user.id)))
    return result.scalars().all()

@router.post("/proxies", response_model=ProxyOut, status_code=201)
async def add_proxy(data: ProxyCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    proxy = Proxy(user_id=str(current_user.id), **data.model_dump())
    db.add(proxy)
    await db.commit()
    await db.refresh(proxy)
    return proxy

@router.delete("/proxies/{proxy_id}", response_model=MessageResponse)
async def delete_proxy(proxy_id: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await db.execute(delete(Proxy).where(Proxy.id == proxy_id, Proxy.user_id == str(current_user.id)))
    await db.commit()
    return MessageResponse(message="Proxy deleted")