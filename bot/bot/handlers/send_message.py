import logging
import math

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.db import (
    get_user_by_chat_id,
    get_user_by_tag,
    get_all_users_except,
    create_message,
)
from bot.states import SendMessage
from bot.keyboards import (
    main_menu_keyboard,
    pagination_keyboard,
    anonymity_keyboard,
)

logger = logging.getLogger(__name__)
router = Router()

USERS_PER_PAGE = 10


async def _check_registered(message: Message, state: FSMContext) -> bool:
    """Return True if user is registered, otherwise redirect to registration."""
    user = await get_user_by_chat_id(message.chat.id)
    if not user:
        await state.clear()
        from bot.handlers.registration import cmd_start
        await cmd_start(message, state)
        return False
    return True


async def _send_user_list(message: Message, tag: str, page: int) -> None:
    users = await get_all_users_except(tag)
    if not users:
        await message.answer("😔 Пока нет зарегистрированных пользователей, кроме тебя.")
        return

    total_pages = math.ceil(len(users) / USERS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))

    start = page * USERS_PER_PAGE
    end = start + USERS_PER_PAGE
    page_users = users[start:end]

    lines = [f"👤 @{u['telegram_tag']} — {u['about']}" for u in page_users]
    text = "📋 Выбери адресата и напиши его тэг с символом @\n\n" + "\n".join(lines)

    await message.answer(
        text,
        reply_markup=pagination_keyboard(page, total_pages, "users"),
    )


@router.message(F.text == "💘 Выбрать адресата")
async def choose_recipient(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.from_user.username:
        return
    if not await _check_registered(message, state):
        return

    tag = message.from_user.username
    await state.set_state(SendMessage.choosing_recipient)
    await state.update_data(page=0)
    await _send_user_list(message, tag, 0)


@router.callback_query(F.data.startswith("users_"))
async def paginate_users(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message or not callback.from_user or not callback.from_user.username:
        await callback.answer()
        return

    data = callback.data  # e.g. users_next_0  or users_prev_2
    parts = data.split("_")
    direction = parts[1]
    current_page = int(parts[2])

    if direction == "next":
        new_page = current_page + 1
    else:
        new_page = current_page - 1

    tag = callback.from_user.username
    users = await get_all_users_except(tag)
    total_pages = math.ceil(len(users) / USERS_PER_PAGE) if users else 1
    new_page = max(0, min(new_page, total_pages - 1))

    start = new_page * USERS_PER_PAGE
    end = start + USERS_PER_PAGE
    page_users = users[start:end]

    lines = [f"👤 @{u['telegram_tag']} — {u['about']}" for u in page_users]
    text = "📋 Выбери адресата и напиши его тэг с символом @\n\n" + "\n".join(lines)

    try:
        await callback.message.edit_text(
            text,
            reply_markup=pagination_keyboard(new_page, total_pages, "users"),
        )
    except Exception:
        pass
    await callback.answer()


@router.message(SendMessage.choosing_recipient)
async def process_recipient(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.from_user.username:
        return
    if not message.text:
        await message.answer("⚠️ Пожалуйста, отправь текстовое сообщение с тэгом пользователя (например, @username).\n↩️ Чтобы отменить и вернуться в меню, введи /start")
        return

    # Check if user is still registered
    user = await get_user_by_chat_id(message.chat.id)
    if not user:
        await state.clear()
        from bot.handlers.registration import cmd_start
        await cmd_start(message, state)
        return

    text = message.text.strip()
    if not text.startswith("@"):
        await message.answer("⚠️ Введи тэг пользователя в формате @username.\n↩️ Чтобы отменить и вернуться в меню, введи /start")
        return

    target_tag = text[1:]
    my_tag = message.from_user.username

    if target_tag == my_tag:
        await message.answer("🙃 Самому себе отправить послание не получится :)\n↩️ Чтобы отменить и вернуться в меню, введи /start")
        return

    target_user = await get_user_by_tag(target_tag)
    if not target_user:
        await message.answer("🔍 Такого пользователя у нас пока нет.\n↩️ Чтобы отменить и вернуться в меню, введи /start")
        return

    await state.update_data(recipient_tag=target_tag)
    await state.set_state(SendMessage.choosing_anonymity)
    await message.answer(
        "🎭 Твое послание анонимное?",
        reply_markup=anonymity_keyboard(),
    )


@router.callback_query(SendMessage.choosing_anonymity, F.data == "anon_yes")
async def anon_yes(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(is_anonymous=True)
    await state.set_state(SendMessage.writing_message)
    if callback.message:
        await callback.message.answer("✍️ Напиши свое послание.")
    await callback.answer()


@router.callback_query(SendMessage.choosing_anonymity, F.data == "anon_no")
async def anon_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(is_anonymous=False)
    await state.set_state(SendMessage.writing_message)
    if callback.message:
        await callback.message.answer("✍️ Напиши свое послание.")
    await callback.answer()


@router.message(SendMessage.writing_message)
async def process_message_text(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.from_user.username:
        return
    if not message.text:
        await message.answer("⚠️ Пожалуйста, отправь текстовое сообщение.\n↩️ Чтобы отменить и вернуться в меню, введи /start")
        return

    # Check if user is still registered
    user = await get_user_by_chat_id(message.chat.id)
    if not user:
        await state.clear()
        from bot.handlers.registration import cmd_start
        await cmd_start(message, state)
        return

    if len(message.text) > 200:
        await message.answer("⚠️ Слишком длинное сообщение, максимум - 50 символов\n↩️ Чтобы отменить и вернуться в меню, введи /start")
        return

    data = await state.get_data()
    recipient_tag = data.get("recipient_tag", "")
    is_anonymous = data.get("is_anonymous", False)
    sender_tag = message.from_user.username

    try:
        await create_message(
            sender_tag=sender_tag,
            receiver_tag=recipient_tag,
            text=message.text,
            is_anonymous=is_anonymous,
        )
    except Exception:
        logger.exception("Failed to create message")
        await message.answer("❌ Произошла ошибка при отправке послания. Попробуй ещё раз.")
        await state.clear()
        await message.answer(
            "💌 Выбери, кому отправить послание, или посмотри свои послания",
            reply_markup=main_menu_keyboard(),
        )
        return

    await state.clear()
    await message.answer("✅ Послание отправлено!")
    await message.answer(
        "💌 Выбери, кому отправить послание, или посмотри свои послания",
        reply_markup=main_menu_keyboard(),
    )
