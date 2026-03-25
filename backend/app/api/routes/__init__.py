"""
api/routes/ — FastAPI route handlers
"""
# ═══════════════════════════════════════════════════════════════
# routes/auth.py
# ═══════════════════════════════════════════════════════════════
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db
from app.models import User

auth_router = APIRouter(prefix="/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

ALGORITHM = "HS256"


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str | None = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


def create_token(sub: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": sub, "exp": expire}, settings.SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: AsyncSession = Depends(get_db),
) -> User:
    credentials_exc = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise credentials_exc
    except JWTError:
        raise credentials_exc
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise credentials_exc
    return user


@auth_router.post("/register", response_model=Token)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).where(User.email == data.email))
    if res.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = User(
        email=data.email,
        password=pwd_context.hash(data.password),
        full_name=data.full_name,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return Token(access_token=create_token(str(user.id)))


@auth_router.post("/token", response_model=Token)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(User).where(User.email == form.username))
    user = res.scalar_one_or_none()
    if not user or not pwd_context.verify(form.password, user.password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return Token(access_token=create_token(str(user.id)))


# ═══════════════════════════════════════════════════════════════
# routes/accounts.py
# ═══════════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models import TgAccount, Proxy
from app.services.account_manager import import_session_string, health_check_all

accounts_router = APIRouter(prefix="/accounts", tags=["accounts"])


class ImportSessionRequest(BaseModel):
    phone: str
    api_id: int
    api_hash: str
    session_string: str
    proxy_id: str | None = None


class ProxyCreate(BaseModel):
    label: str | None = None
    protocol: str = "socks5"
    host: str
    port: int
    username: str | None = None
    password: str | None = None


@accounts_router.get("/")
async def list_accounts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(TgAccount).where(TgAccount.user_id == current_user.id))
    accounts = res.scalars().all()
    return [
        {
            "id": a.id, "phone": a.phone, "username": a.username,
            "first_name": a.first_name, "status": a.status,
            "last_seen": a.last_seen, "proxy_id": a.proxy_id,
        }
        for a in accounts
    ]


@accounts_router.post("/import-session")
async def import_session(
    data: ImportSessionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    account = await import_session_string(
        db=db,
        user_id=str(current_user.id),
        phone=data.phone,
        api_id=data.api_id,
        api_hash=data.api_hash,
        session_string=data.session_string,
        proxy_id=data.proxy_id,
    )
    return {"id": account.id, "status": account.status, "username": account.username}


@accounts_router.post("/health-check")
async def trigger_health_check(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    accounts = await health_check_all(db, str(current_user.id))
    return {"checked": len(accounts)}


@accounts_router.delete("/{account_id}")
async def delete_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        delete(TgAccount).where(
            TgAccount.id == account_id,
            TgAccount.user_id == current_user.id
        )
    )
    await db.commit()
    return {"deleted": True}


@accounts_router.get("/proxies")
async def list_proxies(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Proxy).where(Proxy.user_id == current_user.id))
    return [{"id": p.id, "label": p.label, "protocol": p.protocol, "host": p.host, "port": p.port, "is_active": p.is_active} for p in res.scalars().all()]


@accounts_router.post("/proxies")
async def add_proxy(data: ProxyCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    proxy = Proxy(user_id=current_user.id, **data.model_dump())
    db.add(proxy)
    await db.commit()
    await db.refresh(proxy)
    return {"id": proxy.id}


# ═══════════════════════════════════════════════════════════════
# routes/channels.py
# ═══════════════════════════════════════════════════════════════
channels_router = APIRouter(prefix="/channels", tags=["channels"])


class AnalyzeRequest(BaseModel):
    account_id: str
    channel_username: str


class SearchRequest(BaseModel):
    account_id: str
    query: str
    limit: int = 20


@channels_router.get("/")
async def list_channels(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import Channel
    res = await db.execute(select(Channel).where(Channel.user_id == current_user.id))
    chs = res.scalars().all()
    return [
        {
            "id": c.id, "username": c.username, "title": c.title,
            "member_count": c.member_count, "engagement_rate": c.engagement_rate,
            "ai_score": c.ai_score, "is_monitored": c.is_monitored,
        }
        for c in chs
    ]


@channels_router.post("/analyze")
async def analyze(data: AnalyzeRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import TgAccount, Channel
    from app.services.channel_analyzer import analyze_channel
    res = await db.execute(select(TgAccount).where(TgAccount.id == data.account_id, TgAccount.user_id == current_user.id))
    account = res.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "Account not found")
    channel = await analyze_channel(db, account, data.channel_username, str(current_user.id))
    if not channel:
        raise HTTPException(400, "Could not analyze channel")
    return {"id": channel.id, "title": channel.title, "ai_score": channel.ai_score, "engagement_rate": channel.engagement_rate}


@channels_router.post("/search")
async def search(data: SearchRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import TgAccount
    from app.services.channel_analyzer import search_channels
    from app.services.account_manager import get_or_create_client
    res = await db.execute(select(TgAccount).where(TgAccount.id == data.account_id, TgAccount.user_id == current_user.id))
    account = res.scalar_one_or_none()
    if not account:
        raise HTTPException(404, "Account not found")
    client = await get_or_create_client(account)
    results = await search_channels(client, data.query, data.limit)
    return results


# ═══════════════════════════════════════════════════════════════
# routes/automation.py
# ═══════════════════════════════════════════════════════════════
automation_router = APIRouter(prefix="/automation", tags=["automation"])


class TaskCreate(BaseModel):
    account_id: str
    channel_id: str
    task_type: str
    persona: str = "friendly"
    config: dict = {}


class ScheduledPostCreate(BaseModel):
    account_id: str
    channel_id: str
    content: str
    scheduled_at: datetime
    auto_edit_at: datetime | None = None
    edit_content: str | None = None


@automation_router.get("/tasks")
async def list_tasks(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import AutomationTask
    res = await db.execute(select(AutomationTask).where(AutomationTask.user_id == current_user.id))
    tasks = res.scalars().all()
    return [{"id": t.id, "task_type": t.task_type, "status": t.status, "persona": t.persona, "run_count": t.run_count} for t in tasks]


@automation_router.post("/tasks")
async def create_task(data: TaskCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import AutomationTask
    task = AutomationTask(user_id=current_user.id, **data.model_dump(), next_run=datetime.now(timezone.utc))
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return {"id": task.id, "status": task.status}


@automation_router.patch("/tasks/{task_id}/status")
async def update_task_status(task_id: str, status: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import AutomationTask
    from sqlalchemy import update as sqlupdate
    if status not in ("running", "paused", "stopped"):
        raise HTTPException(400, "Invalid status")
    await db.execute(
        sqlupdate(AutomationTask).where(AutomationTask.id == task_id, AutomationTask.user_id == current_user.id).values(status=status)
    )
    await db.commit()
    return {"updated": True}


@automation_router.get("/logs")
async def get_logs(limit: int = 50, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import ActivityLog
    from sqlalchemy import desc
    res = await db.execute(
        select(ActivityLog).where(ActivityLog.user_id == current_user.id)
        .order_by(desc(ActivityLog.created_at)).limit(limit)
    )
    logs = res.scalars().all()
    return [{"id": l.id, "event_type": l.event_type, "success": l.success, "created_at": l.created_at, "details": l.details} for l in logs]


@automation_router.post("/scheduled-posts")
async def create_scheduled_post(data: ScheduledPostCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models import ScheduledPost
    post = ScheduledPost(user_id=current_user.id, **data.model_dump())
    db.add(post)
    await db.commit()
    await db.refresh(post)
    return {"id": post.id, "status": post.status}
