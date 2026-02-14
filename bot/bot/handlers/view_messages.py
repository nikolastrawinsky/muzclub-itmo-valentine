import logging
import math

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.db import get_user_by_chat_id, get_messages_for_user
from bot.states import ViewMessages
from bot.keyboards import main_menu_keyboard, pagination_keyboard

logger = logging.getLogger(__name__)
router = Router()


def _format_message(msg: dict, index: int, total: int) -> str:
    lines: list[str] = []
    if not msg["is_anonymous"]:
        lines.append(f"👤 Отправитель: @{msg['sender_tag']}")
        if msg.get("sender_about"):
            lines.append(f"ℹ️ О себе: {msg['sender_about']}")
    else:
        lines.append("🎭 Анонимное послание")
    lines.append(f"\n💬 Послание:\n{msg['text']}")
    return "\n".join(lines)


@router.message(F.text == "📬 Послания для меня")
async def view_messages(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.from_user.username:
        return

    user = await get_user_by_chat_id(message.chat.id)
    if not user:
        await state.clear()
        from bot.handlers.registration import cmd_start
        await cmd_start(message, state)
        return

    tag = message.from_user.username
    messages = await get_messages_for_user(tag)

    if not messages:
        await message.answer(
            "📭 Посланий для тебя пока нет. Проверь позже, может что-нибудь ещё придёт :)"
        )
        return

    total = len(messages)
    msg = dict(messages[0])
    text = _format_message(msg, 0, total)
    total_pages = total

    await state.set_state(ViewMessages.viewing)
    await state.update_data(tag=tag)
    await message.answer(
        text,
        reply_markup=pagination_keyboard(0, total_pages, "msg"),
    )


@router.callback_query(F.data.startswith("msg_"))
async def paginate_messages(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message or not callback.from_user or not callback.from_user.username:
        await callback.answer()
        return

    data_str = callback.data
    parts = data_str.split("_")
    direction = parts[1]
    current_page = int(parts[2])

    if direction == "next":
        new_page = current_page + 1
    else:
        new_page = current_page - 1

    tag = callback.from_user.username
    messages = await get_messages_for_user(tag)

    if not messages:
        try:
            await callback.message.edit_text(
                "📭 Посланий для тебя пока нет. Проверь позже, может что-нибудь ещё придёт :)"
            )
        except Exception:
            pass
        await callback.answer()
        return

    total = len(messages)
    new_page = max(0, min(new_page, total - 1))

    msg = dict(messages[new_page])
    text = _format_message(msg, new_page, total)

    try:
        await callback.message.edit_text(
            text,
            reply_markup=pagination_keyboard(new_page, total, "msg"),
        )
    except Exception:
        pass
    await callback.answer()
