from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.config import settings

# Database — supports sqlite+aiosqlite:// and postgresql+asyncpg://
if settings.DATABASE_URL.startswith("sqlite"):
    _connect_args = {"check_same_thread": False}
    engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG, connect_args=_connect_args)
else:
    _connect_args = {"statement_cache_size": 0} if "asyncpg" in settings.DATABASE_URL else {}
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DEBUG,
        connect_args=_connect_args,
        pool_pre_ping=True,
    )


async def init_engine():
    """Initialize database schema safely across concurrent cold starts."""
    from app.models import Base

    async with engine.begin() as conn:
        if settings.DATABASE_URL.startswith("sqlite"):
            await conn.exec_driver_sql("PRAGMA journal_mode=WAL")
            await conn.exec_driver_sql("PRAGMA busy_timeout=5000")
        elif settings.DATABASE_URL.startswith("postgresql"):
            await conn.exec_driver_sql("SELECT pg_advisory_xact_lock(72839104)")
        await conn.run_sync(Base.metadata.create_all)

async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# Redis (optional — gracefully skipped if unavailable)
_redis = None


async def get_redis():
    global _redis
    if _redis is None and not settings.DATABASE_URL.startswith("sqlite"):
        try:
            from redis.asyncio import Redis
            _redis = Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=2)
        except Exception:
            pass
    return _redis


async def close_redis():
    global _redis
    if _redis:
        try:
            await _redis.close()
        except Exception:
            pass
        _redis = None
