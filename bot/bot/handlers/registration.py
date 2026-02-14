import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

from bot.db import get_user_by_chat_id, create_user
from bot.states import Registration
from bot.keyboards import confirm_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)
router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    if not message.from_user or not message.from_user.username:
        await message.answer("⚠️ Для использования бота необходимо иметь username в Telegram.")
        return

    user = await get_user_by_chat_id(message.chat.id)
    if user:
        await state.clear()
        await message.answer(
            "💌 Выбери, кому отправить послание, или посмотри свои послания",
            reply_markup=main_menu_keyboard(),
        )
        return

    await state.clear()
    await state.set_state(Registration.waiting_for_about)
    await message.answer(
        "✏️ Напиши свое имя и немного о себе, чтобы другие могли узнать тебя"
    )


@router.message(Registration.waiting_for_about)
async def process_about(message: Message, state: FSMContext) -> None:
    if not message.text:
        await message.answer("⚠️ Пожалуйста, отправь текстовое сообщение.")
        return

    if len(message.text) > 50:
        await message.answer("⚠️ Слишком длинное сообщение, максимум - 50 символов")
        return

    await state.update_data(about=message.text)
    await state.set_state(Registration.confirming)
    await message.answer(
        f"📝 Твой ввод: {message.text}. Всё верно?",
        reply_markup=confirm_keyboard(),
    )


@router.callback_query(Registration.confirming, F.data == "confirm_yes")
async def confirm_yes(callback: CallbackQuery, state: FSMContext) -> None:
    if not callback.message or not callback.from_user:
        return

    data = await state.get_data()
    about = data.get("about", "")
    tag = callback.from_user.username
    chat_id = callback.message.chat.id

    if not tag:
        await callback.message.answer("⚠️ Для использования бота необходимо иметь username в Telegram.")
        await callback.answer()
        return

    try:
        await create_user(tag=tag, chat_id=chat_id, about=about)
    except Exception:
        logger.exception("Failed to create user")
        await callback.message.answer("❌ Произошла ошибка при регистрации. Попробуй ещё раз: /start")
        await state.clear()
        await callback.answer()
        return

    await state.clear()
    await callback.message.answer(
        "💌 Выбери, кому отправить послание, или посмотри свои послания",
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(Registration.confirming, F.data == "confirm_no")
async def confirm_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Registration.waiting_for_about)
    if callback.message:
        await callback.message.answer(
            "✏️ Напиши свое имя и немного о себе, чтобы другие могли узнать тебя"
        )
    await callback.answer()
