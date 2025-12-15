from aiogram.fsm.state import State,StatesGroup


class LoginState(StatesGroup):
    username = State()
    password = State()
class SignupStates(StatesGroup):
    username = State()
    phone = State()
    password = State()
class OrderStates(StatesGroup):
    promokod = State()
    manzil = State()