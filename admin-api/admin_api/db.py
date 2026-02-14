import asyncpg
import logging

logger = logging.getLogger(__name__)

_pool: asyncpg.Pool | None = None


async def create_pool(dsn: str) -> asyncpg.Pool:
    global _pool
    raw_dsn = dsn.replace("postgresql+asyncpg://", "postgresql://")
    _pool = await asyncpg.create_pool(dsn=raw_dsn, min_size=2, max_size=10)
    logger.info("Database pool created")
    return _pool


async def close_pool() -> None:
    global _pool
    if _pool:
        await _pool.close()
        _pool = None
        logger.info("Database pool closed")


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool is not initialized")
    return _pool


async def clear_messages() -> None:
    pool = get_pool()
    await pool.execute("DELETE FROM messages")


async def clear_users() -> None:
    pool = get_pool()
    # Messages will be cascade-deleted due to FK
    await pool.execute("DELETE FROM messages")
    await pool.execute("DELETE FROM users")


async def delete_user_by_tag(tag: str) -> bool:
    pool = get_pool()
    # Messages cascade-delete with the foreign key
    result = await pool.execute("DELETE FROM users WHERE telegram_tag = $1", tag)
    return result == "DELETE 1"
