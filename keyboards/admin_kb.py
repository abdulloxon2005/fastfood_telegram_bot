from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)


def admin_main_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Taom qo'shish"), KeyboardButton(text="📂 Kategoriyalar boshqaruvi")],
            [KeyboardButton(text="🍔 Taomlar boshqaruvi"), KeyboardButton(text="📦 Aktiv buyurtmalar")],
            [KeyboardButton(text="🎟 Promokodlar"), KeyboardButton(text="📢 Xabarnoma yuborish")],
            [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="🏠 Asosiy menyu")]
        ],
        resize_keyboard=True
    )


def admin_categories_manage_kb(categories: list) -> InlineKeyboardMarkup:
    keyboard = []
    for cat in categories:
        keyboard.append([
            InlineKeyboardButton(text=f"📂 {cat['name']}", callback_data="noop"),
            InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"adm_delcat_{cat['id']}")
        ])
    keyboard.append([InlineKeyboardButton(text="➕ Yangi kategoriya qo'shish", callback_data="adm_add_category")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def admin_food_manage_kb(foods: list, category_id: int) -> InlineKeyboardMarkup:
    keyboard = []
    for food in foods:
        avail_icon = "🟢" if food['is_available'] else "🔴"
        keyboard.append([
            InlineKeyboardButton(text=f"{avail_icon} {food['name']} ({food['price']:,.0f} so'm)", callback_data="noop"),
            InlineKeyboardButton(text="🔄 Status", callback_data=f"adm_togglefood_{food['id']}_{category_id}"),
            InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"adm_delfood_{food['id']}_{category_id}")
        ])

    keyboard.append([InlineKeyboardButton(text="➕ Yangi taom qo'shish", callback_data=f"adm_addfood_{category_id}")])
    keyboard.append([InlineKeyboardButton(text="🔙 Kategoriyalarga qaytish", callback_data="adm_manage_cats")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def admin_order_actions_kb(order_id: int, current_status: str) -> InlineKeyboardMarkup:
    buttons = []

    if current_status == 'pending':
        buttons.append([InlineKeyboardButton(text="✅ Qabul qilish", callback_data=f"ordstat_{order_id}_accepted")])
        buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"ordstat_{order_id}_cancelled")])
    elif current_status == 'accepted':
        buttons.append([InlineKeyboardButton(text="👨‍🍳 Tayyorlanmoqda", callback_data=f"ordstat_{order_id}_preparing")])
        buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"ordstat_{order_id}_cancelled")])
    elif current_status == 'preparing':
        buttons.append([InlineKeyboardButton(text="🛵 Yo'lda (Kuryerda)", callback_data=f"ordstat_{order_id}_delivering")])
        buttons.append([InlineKeyboardButton(text="🎉 Yetkazildi (Yopish)", callback_data=f"ordstat_{order_id}_completed")])
    elif current_status == 'delivering':
        buttons.append([InlineKeyboardButton(text="🎉 Yetkazildi (Yopish)", callback_data=f"ordstat_{order_id}_completed")])
        buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"ordstat_{order_id}_cancelled")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_promo_manage_kb(promos: list) -> InlineKeyboardMarkup:
    keyboard = []
    for promo in promos:
        status_icon = "🟢" if promo['is_active'] and promo['current_uses'] < promo['max_uses'] else "🔴"
        keyboard.append([
            InlineKeyboardButton(
                text=f"{status_icon} {promo['code']} (-{promo['discount_amount']:,.0f} so'm) [{promo['current_uses']}/{promo['max_uses']}]",
                callback_data="noop"
            ),
            InlineKeyboardButton(text="🗑", callback_data=f"adm_delpromo_{promo['id']}")
        ])
    keyboard.append([InlineKeyboardButton(text="➕ Yangi promokod qo'shish", callback_data="adm_add_promo")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def admin_active_orders_kb(orders: list) -> InlineKeyboardMarkup:
    keyboard = []
    status_icons = {
        'pending': '⏳', 'accepted': '✅', 'preparing': '👨‍🍳', 'delivering': '🛵'
    }
    for order in orders:
        icon = status_icons.get(order['status'], '📦')
        keyboard.append([
            InlineKeyboardButton(
                text=f"{icon} #{order['id']} - {order.get('full_name', 'Mijoz')} - {order['total_price']:,.0f} so'm",
                callback_data=f"adm_vieworder_{order['id']}"
            )
        ])
    if not orders:
        keyboard.append([InlineKeyboardButton(text="📭 Hozircha aktiv buyurtmalar yo'q", callback_data="noop")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


MONTHS_UZ = [
    (1, "Yanvar"), (2, "Fevral"), (3, "Mart"), (4, "Aprel"),
    (5, "May"), (6, "Iyun"), (7, "Iyul"), (8, "Avgust"),
    (9, "Sentyabr"), (10, "Oktyabr"), (11, "Noyabr"), (12, "Dekabr")
]


def admin_stats_overview_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Oylik hisobot (Yil va Oyni tanlash)", callback_data="stat_choose_year")],
        [InlineKeyboardButton(text="🔄 Yangilash", callback_data="stat_overview")]
    ])


def admin_stats_years_kb(years: list) -> InlineKeyboardMarkup:
    keyboard = []
    row = []
    for y in years:
        row.append(InlineKeyboardButton(text=f"📅 {y}-yil", callback_data=f"stat_year_{y}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton(text="🔙 Umumiy statistikaga qaytish", callback_data="stat_overview")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def admin_stats_months_kb(year: int) -> InlineKeyboardMarkup:
    keyboard = []
    row = []
    for m_num, m_name in MONTHS_UZ:
        row.append(InlineKeyboardButton(text=f"{m_name}", callback_data=f"stat_month_{year}_{m_num}"))
        if len(row) == 3:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton(text="🔙 Yilni o'zgartirish", callback_data="stat_choose_year")])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def admin_stats_report_actions_kb(year: int, month: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📄 PDF hisobotni yuklab olish", callback_data=f"pdf_stat_{year}_{month}")],
        [InlineKeyboardButton(text="📅 Boshqa oyni tanlash", callback_data=f"stat_year_{year}")],
        [InlineKeyboardButton(text="📊 Umumiy statistika", callback_data="stat_overview")]
    ])

