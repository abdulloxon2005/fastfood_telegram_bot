from aiogram.types import KeyboardButton,ReplyKeyboardMarkup

asosiy_menyu = ReplyKeyboardMarkup(keyboard=[
    [KeyboardButton(text='Royxatdan otish')],
    [KeyboardButton(text='Login qilish')],
    [KeyboardButton(text='Mahsulotlarni korish')],

],resize_keyboard=True)

login_menyu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Buyurtmalar tarixi")],
        [KeyboardButton(text="Mahsulotlarni korish")],
        [KeyboardButton(text="Buyurtmani yuborish")],

    ],
    resize_keyboard=True
)