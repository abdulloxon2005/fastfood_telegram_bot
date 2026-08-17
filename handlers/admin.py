import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardRemove,
    InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile
)
from aiogram.fsm.context import FSMContext

from database.db import (
    get_user, get_categories, add_category, delete_category,
    get_foods_by_category, add_food, toggle_food_availability, delete_food,
    add_promocode, get_order_stats, get_all_user_ids, update_order_status, get_order_by_id,
    get_promocodes, delete_promocode, get_active_orders,
    get_available_order_years, get_monthly_stats
)
from keyboards.admin_kb import (
    admin_main_kb, admin_categories_manage_kb, admin_food_manage_kb, admin_order_actions_kb,
    admin_promo_manage_kb, admin_active_orders_kb,
    admin_stats_overview_kb, admin_stats_years_kb, admin_stats_months_kb,
    admin_stats_report_actions_kb, MONTHS_UZ
)
from services.pdf_generator import generate_monthly_report_pdf
from keyboards.client_kb import main_menu_kb, categories_kb
from states import AdminCategoryState, AdminFoodState, AdminPromoState, AdminBroadcastState
from config import ADMIN_IDS

router = Router()

STATUS_MESSAGES = {
    "accepted": "✅ Sizning **#{order_id}** raqamli buyurtmangiz qabul qilindi!",
    "preparing": "👨‍🍳 Sizning **#{order_id}** raqamli buyurtmangiz tayyorlanmoqda!",
    "delivering": "🛵 Sizning **#{order_id}** raqamli buyurtmangiz kuryerga berildi va yo'lda!",
    "completed": "🎉 Sizning **#{order_id}** raqamli buyurtmangiz muvaffaqiyatli yetkazib berildi! Xaridingiz uchun rahmat!",
    "cancelled": "❌ Sizning **#{order_id}** raqamli buyurtmangiz bekor qilindi."
}


async def is_admin_user(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def check_admin(message: Message) -> bool:
    user_id = message.from_user.id
    if user_id in ADMIN_IDS:
        return True
    await message.answer(
        f"❌ **Siz adminlar ro'yxatida emassiz!**\n\n"
        f"Sizning Telegram ID ingiz: `{user_id}`\n\n"
        f"Admin panelidan foydalanish uchun **.env** faylini ochib, quyidagicha ID ingizni yozing:\n"
        f"`ADMIN_IDS={user_id}`\n\n"
        f"va botni qayta ishga tushiring (`python main.py`).",
        parse_mode="Markdown"
    )
    return False


@router.message(Command("admin"))
@router.message(F.text.contains("Admin Panel"))
async def handler_admin_panel(message: Message, state: FSMContext):
    await state.clear()
    if not await check_admin(message):
        return

    await message.answer("👨‍💼 **Admin panelga xush kelibsiz!**", parse_mode="Markdown", reply_markup=admin_main_kb())


@router.message(F.text.contains("Taom qo'shish"))
@router.message(F.text.contains("Taom qoshish"))
async def handler_direct_add_food(message: Message, state: FSMContext):
    await state.clear()
    if not await check_admin(message):
        return

    categories = await get_categories(active_only=False)
    if not categories:
        await message.answer("❌ Hali birorta ham kategoriya yaratilmagan!\n\nAvval **📂 Kategoriyalar boshqaruvi** tugmasini bosib, yangi kategoriya qo'shing.", parse_mode="Markdown")
        return

    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=f"📂 {cat['name']}", callback_data=f"adm_addfood_{cat['id']}")])
    await message.answer("➕ **Qaysi kategoriyaga taom qo'shmoqchisiz?**", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))




# --- ORDER STATUS ACTIONS ---

@router.callback_query(F.data.startswith("ordstat_"))
async def handler_admin_order_status_change(callback: CallbackQuery, bot: Bot):
    if not await is_admin_user(callback.from_user.id):
        await callback.answer("Ruxsat berilmagan!", show_alert=True)
        return

    parts = callback.data.split("_")
    order_id = int(parts[1])
    new_status = parts[2]

    order = await get_order_by_id(order_id)
    if not order:
        await callback.answer("Buyurtma topilmadi!", show_alert=True)
        return

    await update_order_status(order_id, new_status)
    await callback.answer(f"Buyurtma statusi o'zgardi: {new_status}")

    # Edit admin keyboard
    await callback.message.edit_reply_markup(reply_markup=admin_order_actions_kb(order_id, new_status))

    # Notify Client
    client_id = order["telegram_id"]
    msg_template = STATUS_MESSAGES.get(new_status)
    if msg_template:
        try:
            await bot.send_message(
                chat_id=client_id,
                text=msg_template.format(order_id=order_id),
                parse_mode="Markdown"
            )
        except Exception:
            pass


# --- CATEGORY MANAGEMENT ---

@router.message(F.text.contains("Kategoriyalar boshqaruvi"))
async def handler_manage_categories(message: Message, state: FSMContext):
    await state.clear()
    if not await check_admin(message):
        return

    categories = await get_categories(active_only=False)
    await message.answer(
        "📂 **Kategoriyalar ro'yxati:**",
        parse_mode="Markdown",
        reply_markup=admin_categories_manage_kb(categories)
    )


@router.callback_query(F.data == "adm_manage_cats")
async def handler_manage_categories_cb(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return

    categories = await get_categories(active_only=False)
    await callback.message.edit_text(
        "📂 **Kategoriyalar ro'yxati:**",
        parse_mode="Markdown",
        reply_markup=admin_categories_manage_kb(categories)
    )
    await callback.answer()


@router.callback_query(F.data == "adm_add_category")
async def handler_add_category_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin_user(callback.from_user.id):
        return

    await callback.message.answer("Yangi kategoriya nomini kiriting:")
    await state.set_state(AdminCategoryState.name)
    await callback.answer()


@router.message(AdminCategoryState.name)
async def handler_add_category_finish(message: Message, state: FSMContext):
    name = message.text.strip()
    await add_category(name)
    await state.clear()

    await message.answer(f"✅ **{name}** kategoriyasi muvaffaqiyatli qo'shildi!", parse_mode="Markdown")
    categories = await get_categories(active_only=False)
    await message.answer("📂 **Kategoriyalar ro'yxati:**", parse_mode="Markdown", reply_markup=admin_categories_manage_kb(categories))


@router.callback_query(F.data.startswith("adm_delcat_"))
async def handler_delete_category(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return

    cat_id = int(callback.data.split("_")[2])
    await delete_category(cat_id)
    await callback.answer("Kategoriya va unga tegishli taomlar o'chirildi!", show_alert=True)

    categories = await get_categories(active_only=False)
    await callback.message.edit_text(
        "📂 **Kategoriyalar ro'yxati:**",
        parse_mode="Markdown",
        reply_markup=admin_categories_manage_kb(categories)
    )


# --- FOOD MANAGEMENT ---

@router.message(F.text.contains("Taomlar boshqaruvi"))
async def handler_manage_foods_menu(message: Message, state: FSMContext):
    await state.clear()
    if not await check_admin(message):
        return

    categories = await get_categories(active_only=False)
    if not categories:
        await message.answer("Avval kategoriya qo'shing!")
        return

    kb = []
    for cat in categories:
        kb.append([InlineKeyboardButton(text=f"🍔 {cat['name']}", callback_data=f"adm_foodcat_{cat['id']}")])
    await message.answer("Qaysi kategoriyadagi taomlarni boshqarmoqchisiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))


@router.callback_query(F.data.startswith("adm_foodcat_"))
async def handler_show_foods_admin(callback: CallbackQuery):
    cat_id = int(callback.data.split("_")[2])
    foods = await get_foods_by_category(cat_id, available_only=False)

    await callback.message.edit_text(
        "🍔 **Taomlar ro'yxati:**\n🟢 = Mavjud, 🔴 = Tugagan",
        parse_mode="Markdown",
        reply_markup=admin_food_manage_kb(foods, cat_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("adm_togglefood_"))
async def handler_toggle_food(callback: CallbackQuery):
    parts = callback.data.split("_")
    food_id = int(parts[2])
    cat_id = int(parts[3])

    await toggle_food_availability(food_id)
    foods = await get_foods_by_category(cat_id, available_only=False)
    await callback.message.edit_text(
        "🍔 **Taomlar ro'yxati:**\n🟢 = Mavjud, 🔴 = Tugagan",
        parse_mode="Markdown",
        reply_markup=admin_food_manage_kb(foods, cat_id)
    )
    await callback.answer("Taom statusi o'zgardi!")


@router.callback_query(F.data.startswith("adm_delfood_"))
async def handler_delete_food(callback: CallbackQuery):
    parts = callback.data.split("_")
    food_id = int(parts[2])
    cat_id = int(parts[3])

    await delete_food(food_id)
    foods = await get_foods_by_category(cat_id, available_only=False)
    await callback.message.edit_text(
        "🍔 **Taomlar ro'yxati:**\n🟢 = Mavjud, 🔴 = Tugagan",
        parse_mode="Markdown",
        reply_markup=admin_food_manage_kb(foods, cat_id)
    )
    await callback.answer("Taom o'chirildi!", show_alert=True)


@router.callback_query(F.data.startswith("adm_addfood_"))
async def handler_add_food_start(callback: CallbackQuery, state: FSMContext):
    cat_id = int(callback.data.split("_")[2])
    await state.update_data(category_id=cat_id)

    await callback.message.answer("Taom nomini kiriting:")
    await state.set_state(AdminFoodState.name)
    await callback.answer()


@router.message(AdminFoodState.name)
async def handler_add_food_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.answer("Taom haqida qisqacha tavsif yozing (yoki '-' deb yuboring):")
    await state.set_state(AdminFoodState.description)


@router.message(AdminFoodState.description)
async def handler_add_food_desc(message: Message, state: FSMContext):
    desc = message.text.strip()
    if desc == "-":
        desc = ""
    await state.update_data(description=desc)
    await message.answer("Taom narxini so'mda kiriting (faqat raqam, masalan: 35000):")
    await state.set_state(AdminFoodState.price)


@router.message(AdminFoodState.price)
async def handler_add_food_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.strip())
        await state.update_data(price=price)
        await message.answer(
            "🖼 **Taom rasmini yuboring:**\n\n"
            "Telegram orqali taom rasmini yuboring (yoki rasmsiz saqlamoqchi bo'lsangiz `-` deb yuboring):",
            parse_mode="Markdown"
        )
        await state.set_state(AdminFoodState.photo)
    except ValueError:
        await message.answer("❌ Iltimos, narxni faqat raqamlarda kiriting:")


@router.message(AdminFoodState.photo)
async def handler_add_food_photo(message: Message, state: FSMContext):
    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id
    elif message.document and message.document.mime_type and message.document.mime_type.startswith("image"):
        photo_id = message.document.file_id
    elif message.text and message.text.strip() != "-":
        await message.answer("❌ Iltimos, taom rasmini yuboring yoki `-` deb yuboring:", parse_mode="Markdown")
        return

    data = await state.get_data()
    await add_food(
        category_id=data["category_id"],
        name=data["name"],
        description=data["description"],
        price=data["price"],
        photo_id=photo_id
    )

    await state.clear()
    await message.answer(f"🎉 **{data['name']}** taomi rasmi bilan muvaffaqiyatli qo'shildi!", parse_mode="Markdown")


# --- PROMOCODE MANAGEMENT ---

@router.message(F.text == "🎟 Promokodlar")
async def handler_promo_menu(message: Message, state: FSMContext):
    if not await check_admin(message):
        return
    await state.clear()
    promos = await get_promocodes()
    if promos:
        await message.answer("🎟 **Mavjud promokodlar:**", parse_mode="Markdown",
                             reply_markup=admin_promo_manage_kb(promos))
    else:
        await message.answer("🎟 Hozircha promokodlar yo'q.\n\nYangi yaratish uchun pastdagi tugmani bosing:",
                             reply_markup=admin_promo_manage_kb([]))


@router.message(AdminPromoState.code)
async def handler_promo_code(message: Message, state: FSMContext):
    await state.update_data(code=message.text.strip().upper())
    await message.answer("Chegirma summasini so'mda kiriting (masalan: 10000):")
    await state.set_state(AdminPromoState.discount)


@router.message(AdminPromoState.discount)
async def handler_promo_discount(message: Message, state: FSMContext):
    try:
        discount = float(message.text.strip())
        await state.update_data(discount=discount)
        await message.answer("Promokod nechta foydalanish uchun mo'ljallangan? (masalan: 50):")
        await state.set_state(AdminPromoState.max_uses)
    except ValueError:
        await message.answer("Iltimos, summani raqamda kiriting:")


@router.message(AdminPromoState.max_uses)
async def handler_promo_max_uses(message: Message, state: FSMContext):
    try:
        max_uses = int(message.text.strip())
        data = await state.get_data()
        await add_promocode(data["code"], data["discount"], max_uses)
        await state.clear()
        await message.answer(f"✅ **{data['code']}** promokodi yaratildi! Chegirma: {data['discount']:,.0f} so'm, Soni: {max_uses} ta.", parse_mode="Markdown")
    except ValueError:
        await message.answer("Iltimos, sonni raqamda kiriting:")


@router.callback_query(F.data == "adm_add_promo")
async def handler_add_promo_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin_user(callback.from_user.id):
        return
    await callback.message.answer("Yangi promokod nomini yozing (masalan: `SUMMER20`):", parse_mode="Markdown")
    await state.set_state(AdminPromoState.code)
    await callback.answer()


@router.callback_query(F.data.startswith("adm_delpromo_"))
async def handler_delete_promo(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return
    promo_id = int(callback.data.split("_")[2])
    await delete_promocode(promo_id)
    await callback.answer("Promokod o'chirildi!", show_alert=True)

    promos = await get_promocodes()
    await callback.message.edit_text(
        "🎟 **Mavjud promokodlar:**" if promos else "🎟 Hozircha promokodlar yo'q.",
        parse_mode="Markdown",
        reply_markup=admin_promo_manage_kb(promos)
    )


@router.message(F.text == "📦 Aktiv buyurtmalar")
async def handler_active_orders(message: Message, state: FSMContext):
    await state.clear()
    if not await check_admin(message):
        return

    orders = await get_active_orders()
    await message.answer(
        f"📦 **Aktiv buyurtmalar ({len(orders)} ta):**",
        parse_mode="Markdown",
        reply_markup=admin_active_orders_kb(orders)
    )


@router.callback_query(F.data.startswith("adm_vieworder_"))
async def handler_view_order_detail(callback: CallbackQuery, bot: Bot):
    if not await is_admin_user(callback.from_user.id):
        return

    order_id = int(callback.data.split("_")[2])
    order = await get_order_by_id(order_id)
    if not order:
        await callback.answer("Buyurtma topilmadi!", show_alert=True)
        return

    user = await get_user(order['telegram_id'])
    items = order.get('items', [])

    full_name = user.get('full_name', "Noma'lum") if user else "Noma'lum"
    phone = user.get('phone', "Noma'lum") if user else "Noma'lum"
    address = order.get('address_text', "Ko'rsatilmagan")

    text = (
        f"📦 **BUYURTMA #{order['id']}**\n\n"
        f"👤 Mijoz: {full_name}\n"
        f"📞 Tel: {phone}\n\n"
        f"📋 **Tarkibi:**\n"
    )
    for item in items:
        text += f"• {item['name']} - {item['count']} dona x {item['price']:,.0f} so'm\n"

    text += f"\n💵 **Jami:** {order['total_price']:,.0f} so'm"
    text += f"\n🛵 **Turi:** {order['delivery_type'].title()}"
    text += f"\n📍 **Manzil:** {address}"
    text += f"\n💳 **To'lov:** {order['payment_type']}"

    await callback.message.answer(
        text,
        parse_mode="Markdown",
        reply_markup=admin_order_actions_kb(order_id, order['status']),
        disable_web_page_preview=True
    )
    await callback.answer()


# --- STATS ---

MONTH_NAMES_MAP = dict(MONTHS_UZ)


async def render_overall_stats_text() -> str:
    stats = await get_order_stats()
    users_count = await get_all_user_ids()

    text = (
        "📊 **AKA-UKA MARKET — UMUMIY STATISTIKA**\n\n"
        f"👥 Jami foydalanuvchilar: **{len(users_count)} ta**\n"
        f"📦 Jami barcha buyurtmalar: **{stats['total_orders']} ta**\n"
        f"✅ Muvaffaqiyatli yetkazilgan: **{stats['completed_orders']} ta**\n"
        f"💰 Umumiy tushum: **{stats['total_revenue']:,.0f} so'm**\n\n"
        "💡 *Muayyan yil va oy bo'yicha batafsil hisobot va PDF yuklab olish uchun pastdagi tugmani bosing:*"
    )
    return text


@router.message(F.text == "📊 Statistika")
async def handler_stats(message: Message):
    if not await check_admin(message):
        return

    text = await render_overall_stats_text()
    await message.answer(text, parse_mode="Markdown", reply_markup=admin_stats_overview_kb())


@router.callback_query(F.data == "stat_overview")
async def handler_stat_overview_cb(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return

    text = await render_overall_stats_text()
    try:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=admin_stats_overview_kb())
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data == "stat_choose_year")
async def handler_stat_choose_year(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return

    years = await get_available_order_years()
    text = "📅 **Qaysi yil uchun hisobotni ko'rmoqchisiz?**\n\nKerakli yilni tanlang:"
    try:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=admin_stats_years_kb(years))
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("stat_year_"))
async def handler_stat_select_year(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return

    year = int(callback.data.split("_")[2])
    text = f"📅 **{year}-yil uchun oyni tanlang:**\n\nKerakli oyni tanlang:"
    try:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=admin_stats_months_kb(year))
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("stat_month_"))
async def handler_stat_select_month(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return

    parts = callback.data.split("_")
    year = int(parts[2])
    month = int(parts[3])
    month_name = MONTH_NAMES_MAP.get(month, f"{month}-oy")

    stats = await get_monthly_stats(year, month)

    text = (
        f"📊 **{year}-YIL {month_name.upper()} OYI HISOBOTI**\n\n"
        f"📦 **Jami buyurtmalar:** {stats['total_orders']} ta\n"
        f"✅ **Yetkazib berilgan:** {stats['completed_orders']} ta\n"
        f"❌ **Bekor qilingan:** {stats['cancelled_orders']} ta\n"
    )
    if stats['other_orders'] > 0:
        text += f"⏳ **Kutilayotgan/Jarayonda:** {stats['other_orders']} ta\n"

    text += f"\n💰 **Jami tushum (savdo):** **{stats['total_revenue']:,.0f} so'm**\n"
    if stats['total_discounts'] > 0:
        text += f"🎟 **Chegirmalar summasi:** -{stats['total_discounts']:,.0f} so'm\n"

    products = stats['products_sold']
    text += "\n🍔 **Sotilgan mahsulotlar (Top):**\n"
    if products:
        for idx, p in enumerate(products[:10], 1):
            text += f"{idx}. **{p['name']}** — {p['count']} dona ({p['total_sum']:,.0f} so'm)\n"
        if len(products) > 10:
            text += f"\n*...va yana {len(products) - 10} xil mahsulot (to'liq ro'yxat PDF hisobotda)*\n"
    else:
        text += "_Ushbu oyda hali yetkazib berilgan buyurtmalar mavjud emas._\n"

    text += "\n📄 _Batafsil rasmiy hisobotni PDF formatida yuklab olishingiz mumkin._"

    try:
        await callback.message.edit_text(
            text,
            parse_mode="Markdown",
            reply_markup=admin_stats_report_actions_kb(year, month)
        )
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("pdf_stat_"))
async def handler_stat_download_pdf(callback: CallbackQuery):
    if not await is_admin_user(callback.from_user.id):
        return

    parts = callback.data.split("_")
    year = int(parts[2])
    month = int(parts[3])
    month_name = MONTH_NAMES_MAP.get(month, f"{month}-oy")

    await callback.answer("⏳ PDF hisobot tayyorlanmoqda...")

    stats = await get_monthly_stats(year, month)
    pdf_bytes = generate_monthly_report_pdf(stats)

    file_name = f"Hisobot_{year}_{month:02d}_AkaUkaMarket.pdf"
    doc_file = BufferedInputFile(pdf_bytes, filename=file_name)

    caption = (
        f"📄 **AKA-UKA MARKET**\n"
        f"📅 **{year}-yil {month_name} oyi uchun savdo hisoboti**\n\n"
        f"📦 Yetkazilgan: {stats['completed_orders']} ta buyurtma\n"
        f"💰 Jami tushum: **{stats['total_revenue']:,.0f} so'm**"
    )

    await callback.message.answer_document(
        document=doc_file,
        caption=caption,
        parse_mode="Markdown"
    )



# --- BROADCAST (RASSILKA) ---

@router.message(F.text == "📢 Xabarnoma yuborish")
async def handler_broadcast_start(message: Message, state: FSMContext):
    if not await check_admin(message):
        return

    await message.answer("📢 Barcha foydalanuvchilarga yubormoqchi bo'lgan xabaringizni (rasm, matn) kiriting:")
    await state.set_state(AdminBroadcastState.message)


@router.message(AdminBroadcastState.message)
async def handler_broadcast_send(message: Message, state: FSMContext, bot: Bot):
    user_ids = await get_all_user_ids()
    await state.clear()

    await message.answer(f"🚀 Xabarni {len(user_ids)} ta foydalanuvchiga yuborish boshlandi...")

    count_success = 0
    count_fail = 0

    for u_id in user_ids:
        try:
            await message.copy_to(chat_id=u_id)
            count_success += 1
            await asyncio.sleep(0.05)
        except Exception:
            count_fail += 1

    await message.answer(
        f"✅ **Xabarnoma yakunlandi!**\n\n"
        f"🟢 Yetkazildi: {count_success} ta\n"
        f"🔴 Yetkazilmadi (bloklangan): {count_fail} ta",
        parse_mode="Markdown"
    )
