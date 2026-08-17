from aiogram.fsm.state import State, StatesGroup


class RegisterState(StatesGroup):
    phone = State()


class OrderState(StatesGroup):
    delivery_type = State()  # 'dostavka' or 'samovyvoz'
    location = State()       # lat, lon
    address_text = State()   # text address
    payment_type = State()   # 'naqd', 'click', 'karta'
    promo_code = State()     # promo code string
    confirm = State()        # confirmation


class AdminCategoryState(StatesGroup):
    name = State()


class AdminFoodState(StatesGroup):
    category_id = State()
    name = State()
    description = State()
    price = State()
    photo = State()


class AdminPromoState(StatesGroup):
    code = State()
    discount = State()
    max_uses = State()


class AdminBroadcastState(StatesGroup):
    message = State()