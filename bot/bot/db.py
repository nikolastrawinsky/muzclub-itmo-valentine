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


# ── User queries ──


async def get_user_by_tag(tag: str) -> asyncpg.Record | None:
    pool = get_pool()
    return await pool.fetchrow("SELECT * FROM users WHERE telegram_tag = $1", tag)


async def get_user_by_chat_id(chat_id: int) -> asyncpg.Record | None:
    pool = get_pool()
    return await pool.fetchrow("SELECT * FROM users WHERE chat_id = $1", chat_id)


async def create_user(tag: str, chat_id: int, about: str) -> None:
    pool = get_pool()
    await pool.execute(
        "INSERT INTO users (telegram_tag, chat_id, about) VALUES ($1, $2, $3)",
        tag,
        chat_id,
        about,
    )


async def get_all_users_except(tag: str) -> list[asyncpg.Record]:
    pool = get_pool()
    return await pool.fetch(
        "SELECT telegram_tag, about FROM users WHERE telegram_tag != $1 ORDER BY id",
        tag,
    )


# ── Message queries ──


async def create_message(
    sender_tag: str, receiver_tag: str, text: str, is_anonymous: bool
) -> None:
    pool = get_pool()
    await pool.execute(
        "INSERT INTO messages (sender_tag, receiver_tag, text, is_anonymous) "
        "VALUES ($1, $2, $3, $4)",
        sender_tag,
        receiver_tag,
        text,
        is_anonymous,
    )


async def get_messages_for_user(tag: str) -> list[asyncpg.Record]:
    pool = get_pool()
    return await pool.fetch(
        "SELECT m.sender_tag, m.text, m.is_anonymous, u.about AS sender_about "
        "FROM messages m "
        "LEFT JOIN users u ON m.sender_tag = u.telegram_tag "
        "WHERE m.receiver_tag = $1 ORDER BY m.id",
        tag,
    )
