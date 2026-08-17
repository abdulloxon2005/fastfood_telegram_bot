from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)


def main_menu_kb(is_admin: bool = False) -> ReplyKeyboardMarkup:
    buttons = [
        [KeyboardButton(text="🍕 Menyu"), KeyboardButton(text="🛒 Savatcha")],
        [KeyboardButton(text="📜 Buyurtmalarim"), KeyboardButton(text="📞 Bog'lanish")],
    ]
    if is_admin:
        buttons.append([KeyboardButton(text="👨‍💼 Admin Panel")])

    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def phone_request_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def categories_kb(categories: list) -> InlineKeyboardMarkup:
    keyboard = []
    for cat in categories:
        keyboard.append([InlineKeyboardButton(text=f"📂 {cat['name']}", callback_data=f"cat_{cat['id']}")])

    keyboard.append([InlineKeyboardButton(text="🛒 Savatchaga o'tish", callback_data="open_cart")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def food_inline_kb(food_id: int, count: int = 1) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="➖", callback_data=f"qty_minus_{food_id}_{count}"),
            InlineKeyboardButton(text=f"{count} dona", callback_data="noop"),
            InlineKeyboardButton(text="➕", callback_data=f"qty_plus_{food_id}_{count}"),
        ],
        [
            InlineKeyboardButton(text="🛒 Savatchaga qo'shish", callback_data=f"addcart_{food_id}_{count}")
        ],
        [
            InlineKeyboardButton(text="🔙 Menyuga qaytish", callback_data="back_to_categories")
        ]
    ])


def cart_inline_kb(cart_items: list) -> InlineKeyboardMarkup:
    keyboard = []
    for item in cart_items:
        food_id = item['food_id']
        count = item['count']
        name = item['name']
        keyboard.append([
            InlineKeyboardButton(text=f"{name}", callback_data="noop"),
            InlineKeyboardButton(text="➖", callback_data=f"cart_minus_{food_id}"),
            InlineKeyboardButton(text=f"{count}", callback_data="noop"),
            InlineKeyboardButton(text="➕", callback_data=f"cart_plus_{food_id}"),
            InlineKeyboardButton(text="❌", callback_data=f"cart_del_{food_id}"),
        ])

    if cart_items:
        keyboard.append([
            InlineKeyboardButton(text="🚀 Buyurtma berish", callback_data="checkout")
        ])
        keyboard.append([
            InlineKeyboardButton(text="🗑 Savatchani tozalash", callback_data="clear_cart")
        ])

    keyboard.append([
        InlineKeyboardButton(text="🍕 Menyu qo'shish", callback_data="back_to_categories")
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def delivery_type_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛵 Yetkazib berish (Dostavka)", callback_data="deliv_dostavka")],
        [InlineKeyboardButton(text="🚶‍♂️ Olib ketish (Samovyvoz)", callback_data="deliv_samovyvoz")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_order")]
    ])


def location_request_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)],
            [KeyboardButton(text="✍️ Matn ko'rinishida yozish")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )


def payment_type_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💵 Naqd pul", callback_data="pay_naqd")],
        [InlineKeyboardButton(text="💳 Click / Payme", callback_data="pay_click")],
        [InlineKeyboardButton(text="💳 Karta orqali o'tkazma", callback_data="pay_karta")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_order")]
    ])


def promo_skip_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭ Promokod yo'q (o'tkazib yuborish)", callback_data="skip_promo")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_order")]
    ])


def order_confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Buyurtmani tasdiqlash", callback_data="confirm_order_final")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_order")]
    ])
