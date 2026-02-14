import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from bot.config import get_settings
from bot.db import create_pool, close_pool
from bot.handlers import registration, send_message, view_messages
from bot.middlewares import RegistrationCheckMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()

    await create_pool(settings.database_url)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=None),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Register middleware
    dp.message.middleware(RegistrationCheckMiddleware())

    # Register routers — registration first so /start is caught properly
    dp.include_router(registration.router)
    dp.include_router(send_message.router)
    dp.include_router(view_messages.router)

    logger.info("Bot starting...")
    try:
        await dp.start_polling(bot)
    finally:
        await close_pool()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
