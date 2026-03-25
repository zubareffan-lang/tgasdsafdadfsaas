"""
services/proxy_checker.py

Tests proxy availability and measures latency.
Used by the health-check Celery task and the /proxies endpoint.
"""
import asyncio
import logging
import time
from typing import Optional

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import Proxy

logger = logging.getLogger(__name__)

TEST_URL = "https://api.telegram.org"   # neutral, always up
TIMEOUT  = 10.0


async def check_proxy(proxy: Proxy) -> tuple[bool, Optional[int]]:
    """
    Attempt an HTTPS request through the proxy.
    Returns (is_alive, latency_ms).
    """
    proxies: dict = {}

    if proxy.protocol in ("socks5", "socks4"):
        auth = f"{proxy.username}:{proxy.password}@" if proxy.username else ""
        proxies = {"https://": f"socks5://{auth}{proxy.host}:{proxy.port}"}
    elif proxy.protocol == "http":
        auth = f"{proxy.username}:{proxy.password}@" if proxy.username else ""
        proxies = {"https://": f"http://{auth}{proxy.host}:{proxy.port}"}
    else:
        # MTProto proxies are handled directly by Telethon, not testable via HTTP
        return True, None

    start = time.monotonic()
    try:
        async with httpx.AsyncClient(proxies=proxies, timeout=TIMEOUT) as client:
            resp = await client.get(TEST_URL)
            resp.raise_for_status()
        latency = int((time.monotonic() - start) * 1000)
        return True, latency
    except Exception as e:
        logger.debug("Proxy %s:%s failed: %s", proxy.host, proxy.port, e)
        return False, None


async def check_all_proxies(db: AsyncSession, user_id: str):
    """
    Run checks on all user proxies concurrently and update DB.
    """
    from datetime import datetime, timezone
    result = await db.execute(
        select(Proxy).where(Proxy.user_id == user_id)
    )
    proxies = list(result.scalars().all())

    async def _check_and_update(proxy: Proxy):
        alive, latency = await check_proxy(proxy)
        proxy.is_active   = alive
        proxy.latency_ms  = latency
        proxy.last_checked = datetime.now(timezone.utc)

    await asyncio.gather(*[_check_and_update(p) for p in proxies])
    await db.commit()
    return proxies
