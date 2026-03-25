"""
api/routes/auth.py — Authentication endpoints (Fixed for Bcrypt & Windows compatibility)
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional # Добавлено Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr # Добавлено для работы схем прямо здесь

from app.core.config import settings
from app.db.session import get_db
from app.models import User
from app.schemas import UserCreate, UserOut, Token, UserUpdate # ДОБАВЛЕН UserUpdate

# --- НОВЫЕ СХЕМЫ (чтобы не было ошибки сохранения) ---
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None
    openai_api_key: Optional[str] = None
    ai_model: Optional[str] = None

# 1. Исправление логов passlib для предотвращения лишних предупреждений
logging.getLogger("passlib").setLevel(logging.ERROR)

# Префикс /auth уже будет добавлен через main.py (как /api/v1/auth)
router = APIRouter(tags=["Auth"])

# 2. КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ: Добавлен bcrypt__ident="2b" для совместимости с новыми версиями bcrypt на Windows
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__ident="2b")

# Ссылка на получение токена должна совпадать с путем в приложении
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")
ALGORITHM = "HS256"

def create_access_token(sub: str) -> str:
    """Генерация JWT токена"""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": sub, "exp": expire}, settings.SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: AsyncSession = Depends(get_db),
) -> User:
    """Проверка текущего пользователя по токену"""
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED, 
        detail="Invalid credentials",
        headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if not user_id:
            raise exc
    except JWTError:
        raise exc
        
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise exc
    return user

# --- ЭНДПОИНТЫ ---

@router.post("/register", response_model=Token, status_code=201)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Регистрация нового пользователя"""
    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Этот Email уже зарегистрирован")
    
    try:
        safe_password = data.password[:72]
        user = User(
            email=data.email,
            password=pwd_context.hash(safe_password),
            full_name=data.full_name,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        access_token = create_access_token(str(user.id))
        return Token(access_token=access_token)
    except Exception as e:
        await db.rollback()
        logging.error(f"Ошибка при регистрации: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сервера: {str(e)}")

@router.post("/token", response_model=Token)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db),
):
    """Вход (получение токена) через OAuth2 форму"""
    result = await db.execute(select(User).where(User.email == form.username))
    user = result.scalar_one_or_none()
    
    if not user or not pwd_context.verify(form.password[:72], user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Неверный email или пароль"
        )
    return Token(access_token=create_access_token(str(user.id)))

@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Получение данных о себе"""
    return current_user

# --- НОВЫЙ ЭНДПОИНТ ДЛЯ СОХРАНЕНИЯ НАСТРОЕК (Добавлено) ---
@router.patch("/me", response_model=UserOut)
async def update_profile(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Обновление профиля (API ключ, модель и др.)"""
    update_data = data.model_dump(exclude_unset=True)
    
    if "password" in update_data and update_data["password"]:
        update_data["password"] = pwd_context.hash(update_data.pop("password")[:72])
    
    for key, value in update_data.items():
        setattr(current_user, key, value)
    
    try:
        db.add(current_user)
        await db.commit()
        await db.refresh(current_user)
        return current_user
    except Exception as e:
        await db.rollback()
        logging.error(f"Ошибка сохранения: {e}")
        raise HTTPException(status_code=500, detail="Ошибка при сохранении данных")