import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message

from bot.db import get_user_by_chat_id
from bot.states import Registration

logger = logging.getLogger(__name__)


class RegistrationCheckMiddleware(BaseMiddleware):
    """
    Middleware that checks if a non-registered user tries to use
    bot features after being deleted from DB. Redirects to registration.
    Skips the /start command handler (it handles this itself).
    """

    async def __call__(
        self,
        handler: Callable[[Message, dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: dict[str, Any],
    ) -> Any:
        state = data.get("state")
        if state:
            current_state = await state.get_state()
            # If user is in registration flow, let them through
            if current_state and current_state.startswith("Registration:"):
                return await handler(event, data)

        # If user sends text that is not /start
        if isinstance(event, Message) and event.text and not event.text.startswith("/start"):
            if event.from_user and event.from_user.username:
                user = await get_user_by_chat_id(event.chat.id)
                if not user:
                    # Reset state and redirect to registration
                    if state:
                        await state.clear()
                        await state.set_state(Registration.waiting_for_about)
                    await event.answer(
                        "✏️ Напиши свое имя и немного о себе, чтобы другие могли узнать тебя"
                    )
                    return

        return await handler(event, data)
