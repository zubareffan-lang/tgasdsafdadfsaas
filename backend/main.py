# C:\tg-saas\backend\main.py
import asyncio
import sys
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# 1. Исправление для Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# 2. Импорт настроек
try:
    from app.core.config import settings
except ImportError:
    class Settings:
        APP_NAME = "TGSaas"
        APP_VERSION = "1.0.0"
        DEBUG = True
        SECRET_KEY = "your-secret-key"
    settings = Settings()

# 3. Настройка логирования
logging.basicConfig(
    level=logging.DEBUG if getattr(settings, "DEBUG", True) else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("api")
logging.getLogger("telethon").setLevel(logging.WARNING)

# 4. Управление жизненным циклом
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(">>> СЕРВЕР ЗАПУЩЕН (v%s)", settings.APP_VERSION)
    yield
    logger.info(">>> ОСТАНОВКА СЕРВЕРА...")
    try:
        from app.services.account_manager import _client_pool
        clients = list(_client_pool.values())
        if clients:
            await asyncio.gather(*[c.disconnect() for c in clients if c.is_connected()], return_exceptions=True)
            logger.info(">>> Все Telegram-сессии закрыты.")
    except Exception as e:
        logger.error("Ошибка при закрытии сессий: %s", e)

# 5. Инициализация FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# 6. Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware для отладки запросов (поможет увидеть 404 в консоли Python)
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.debug(f"Входящий запрос: {request.method} {request.url}")
    response = await call_next(request)
    if response.status_code == 404:
        logger.warning(f"ОШИБКА 404: Путь {request.url.path} не найден")
    return response

# 7. Подключение роутеров
try:
    from app.api.routes.auth import router as auth_router
    from app.api.routes.accounts import router as accounts_router
    from app.api.routes.channels import router as channels_router
    from app.api.routes.automation import router as automation_router

    # Базовый префикс для всех эндпоинтов
    API_V1 = "/api/v1"

    # Регистрируем роутеры
    # ВАЖНО: Убедись, что в файле accounts.py у роутера НЕТ префикса "/accounts", 
    # так как мы задаем его здесь.
    app.include_router(auth_router,       prefix=f"{API_V1}/auth",       tags=["Auth"])
    app.include_router(accounts_router,   prefix=f"{API_V1}/accounts",   tags=["Accounts"])
    app.include_router(channels_router,   prefix=f"{API_V1}/channels",   tags=["Channels"])
    app.include_router(automation_router, prefix=f"{API_V1}/automation", tags=["Automation"])

    logger.info(">>> Все роутеры успешно подключены к %s", API_V1)
except Exception as e:
    logger.error("КРИТИЧЕСКАЯ ОШИБКА ПОДКЛЮЧЕНИЯ РОУТЕРОВ: %s", e, exc_info=True)

# 8. Системные эндпоинты
@app.get("/api/health")
async def health():
    return {"status": "ok", "version": settings.APP_VERSION}

@app.get(f"/api/v1/stats")
async def stats():
    from app.services.account_manager import _client_pool
    return {"active_sessions": len(_client_pool)}