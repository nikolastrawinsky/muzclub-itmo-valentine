from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    waiting_for_about = State()
    confirming = State()


class SendMessage(StatesGroup):
    choosing_recipient = State()
    choosing_anonymity = State()
    writing_message = State()


class ViewMessages(StatesGroup):
    viewing = State()
