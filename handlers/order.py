from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import (
    get_cart, get_user, create_order, check_promocode, use_promocode
)
from keyboards.client_kb import (
    delivery_type_kb, location_request_kb, payment_type_kb,
    promo_skip_kb, order_confirm_kb, main_menu_kb
)
from keyboards.admin_kb import admin_order_actions_kb
from states import OrderState
from config import ADMIN_IDS

router = Router()


@router.callback_query(F.data == "cancel_order")
async def handler_cancel_order(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user = await get_user(callback.from_user.id)
    is_admin = callback.from_user.id in ADMIN_IDS or (user and user.get("is_admin"))

    await callback.message.answer("❌ Buyurtma bekor qilindi.", reply_markup=main_menu_kb(is_admin=is_admin))
    await callback.answer()


@router.callback_query(F.data == "checkout")
async def handler_start_checkout(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    cart_items = await get_cart(user_id)

    if not cart_items:
        await callback.answer("Savatchangiz bo'sh!", show_alert=True)
        return

    total = sum(i['price'] * i['count'] for i in cart_items)
    await state.update_data(cart_items=cart_items, subtotal=total, promo_code="", discount=0)

    await callback.message.answer(
        "🛵 **Yetkazib berish turini tanlang:**",
        parse_mode="Markdown",
        reply_markup=delivery_type_kb()
    )
    await state.set_state(OrderState.delivery_type)
    await callback.answer()


@router.callback_query(OrderState.delivery_type, F.data.startswith("deliv_"))
async def handler_select_delivery_type(callback: CallbackQuery, state: FSMContext):
    deliv_type = callback.data.split("_")[1]
    await state.update_data(delivery_type=deliv_type)

    if deliv_type == "dostavka":
        await callback.message.answer(
            "📍 **Yetkazib berish manzilini yuboring:**\n\n"
            "Pastdagi **📍 Lokatsiyani yuborish** tugmasini bosing yoki manzilni matn shaklida yozing:",
            parse_mode="Markdown",
            reply_markup=location_request_kb()
        )
        await state.set_state(OrderState.location)
    else:
        await state.update_data(address_text="Olib ketish (Samovyvoz)", latitude=None, longitude=None)
        await callback.message.answer(
            "💳 **To'lov turini tanlang:**",
            parse_mode="Markdown",
            reply_markup=payment_type_kb()
        )
        await state.set_state(OrderState.payment_type)

    await callback.answer()


@router.message(OrderState.location, F.location)
async def handler_location_received(message: Message, state: FSMContext):
    lat = message.location.latitude
    lon = message.location.longitude
    maps_link = f"https://www.google.com/maps?q={lat},{lon}"
    address_display = f"📍 Lokatsiya: [Google Xaritada ko'rish]({maps_link})"

    await state.update_data(latitude=lat, longitude=lon, address_text=address_display)

    user = await get_user(message.from_user.id)
    is_admin = message.from_user.id in ADMIN_IDS or (user and user.get("is_admin"))

    await message.answer("✅ Lokatsiyangiz qabul qilindi!", reply_markup=main_menu_kb(is_admin=is_admin))
    await message.answer(
        "💳 **To'lov turini tanlang:**",
        parse_mode="Markdown",
        reply_markup=payment_type_kb()
    )
    await state.set_state(OrderState.payment_type)


@router.message(OrderState.location)
async def handler_address_text_received(message: Message, state: FSMContext):
    address = message.text.strip()
    if address == "✍️ Matn ko'rinishida yozish":
        await message.answer("Iltimos, manzilingizni yozib yuboring (masalan: Chilonzor 5-mavze, 12-uy):")
        return

    await state.update_data(address_text=address, latitude=None, longitude=None)
    user = await get_user(message.from_user.id)
    is_admin = message.from_user.id in ADMIN_IDS or (user and user.get("is_admin"))

    await message.answer("✅ Manzilingiz saqlandi!", reply_markup=main_menu_kb(is_admin=is_admin))
    await message.answer(
        "💳 **To'lov turini tanlang:**",
        parse_mode="Markdown",
        reply_markup=payment_type_kb()
    )
    await state.set_state(OrderState.payment_type)


@router.callback_query(OrderState.payment_type, F.data.startswith("pay_"))
async def handler_select_payment(callback: CallbackQuery, state: FSMContext):
    pay_type = callback.data.split("_")[1]
    pay_name = {"naqd": "Naqd pul", "click": "Click / Payme", "karta": "Karta orqali o'tkazma"}.get(pay_type, pay_type)
    await state.update_data(payment_type=pay_name)

    await callback.message.answer(
        "🎟 **Chegirma uchun promokodingiz bormi?**\n\n"
        "Agar promokod bo'lsa, kodni yozing. Bo'lmasa pastdagi tugmani bosing:",
        parse_mode="Markdown",
        reply_markup=promo_skip_kb()
    )
    await state.set_state(OrderState.promo_code)
    await callback.answer()


@router.callback_query(OrderState.promo_code, F.data == "skip_promo")
async def handler_skip_promo(callback: CallbackQuery, state: FSMContext):
    await show_order_summary(callback.message, state)
    await callback.answer()


@router.message(OrderState.promo_code)
async def handler_promo_text(message: Message, state: FSMContext):
    code = message.text.strip().upper()
    promo = await check_promocode(code)

    if promo:
        discount = promo["discount_amount"]
        await state.update_data(promo_code=code, discount=discount)
        await message.answer(f"🎉 **{code}** promokodi qabul qilindi! Chegirma: **{discount:,.0f} so'm**", parse_mode="Markdown")
    else:
        await message.answer("❌ Noto'g'ri yoki amal qilish muddati tugagan promokod. Promokodsiz davom etiladi.")
        await state.update_data(promo_code="", discount=0)

    await show_order_summary(message, state)


async def show_order_summary(message: Message, state: FSMContext):
    data = await state.get_data()
    cart_items = data.get("cart_items", [])
    subtotal = data.get("subtotal", 0)
    discount = data.get("discount", 0)
    final_total = max(0, subtotal - discount)
    await state.update_data(final_total=final_total)

    summary = "📋 **BUYURTMA TAFSILOTLARI:**\n\n"
    for item in cart_items:
        summary += f"• {item['name']} - {item['count']} dona x {item['price']:,.0f} so'm\n"

    summary += f"\n💰 **Mahsulotlar:** {subtotal:,.0f} so'm"
    if discount > 0:
        summary += f"\n🎟 **Chegirma:** -{discount:,.0f} so'm"
    summary += f"\n💵 **Jami summa:** **{final_total:,.0f} so'm**\n"

    address_val = data.get("address_text", "Ko'rsatilmagan")
    payment_val = data.get("payment_type", "Naqd")
    delivery_val = data.get("delivery_type", "").title()

    summary += f"\n🛵 **Turi:** {delivery_val}"
    summary += f"\n📍 **Manzil:** {address_val}"
    summary += f"\n💳 **To'lov:** {payment_val}\n\n"
    summary += "Buyurtmani tasdiqlaysizmi?"

    await message.answer(summary, parse_mode="Markdown", reply_markup=order_confirm_kb(), disable_web_page_preview=True)
    await state.set_state(OrderState.confirm)


@router.callback_query(OrderState.confirm, F.data == "confirm_order_final")
async def handler_confirm_order_final(callback: CallbackQuery, state: FSMContext, bot: Bot):
    user_id = callback.from_user.id
    user = await get_user(user_id)
    data = await state.get_data()

    cart_items = data.get("cart_items", [])
    final_total = data.get("final_total", 0)
    deliv_type = data.get("delivery_type", "dostavka")
    address_text = data.get("address_text", "")
    lat = data.get("latitude")
    lon = data.get("longitude")
    payment_type = data.get("payment_type", "Naqd")
    promo_code = data.get("promo_code", "")
    discount = data.get("discount", 0)

    if promo_code:
        await use_promocode(promo_code)

    # Save to database
    order_id = await create_order(
        telegram_id=user_id,
        items=cart_items,
        total_price=final_total,
        delivery_type=deliv_type,
        address_text=address_text,
        latitude=lat,
        longitude=lon,
        payment_type=payment_type,
        promo_code=promo_code,
        discount_amount=discount
    )

    await state.clear()
    is_admin = user_id in ADMIN_IDS or (user and user.get("is_admin"))

    await callback.message.answer(
        f"✅ **Buyurtmangiz qabul qilindi!**\n\n"
        f"🆔 Buyurtma raqami: **#{order_id}**\n"
        f"💵 Jami: **{final_total:,.0f} so'm**\n\n"
        f"Tez orada operatorlarimiz siz bilan bog'lanishadi. Rahmat!",
        parse_mode="Markdown",
        reply_markup=main_menu_kb(is_admin=is_admin)
    )
    await callback.answer()

    # Notify Admins
    user_name = user.get("full_name", "Mijoz") if user else "Mijoz"
    user_phone = user.get("phone", "Noma'lum") if user else "Noma'lum"
    user_username = callback.from_user.username or "username_yoq"

    admin_text = (
        f"📥 **YANGI BUYURTMA #{order_id}**\n\n"
        f"👤 Mijoz: {user_name} (@{user_username})\n"
        f"📞 Tel: {user_phone}\n\n"
        f"📋 **Tarkibi:**\n"
    )
    for item in cart_items:
        admin_text += f"• {item['name']} - {item['count']} dona x {item['price']:,.0f} so'm\n"

    admin_text += f"\n💵 **Jami summa:** **{final_total:,.0f} so'm**"
    admin_text += f"\n🛵 **Turi:** {deliv_type.title()}"
    admin_text += f"\n📍 **Manzil:** {address_text}"
    admin_text += f"\n💳 **To'lov:** {payment_type}"

    for admin_id in ADMIN_IDS:
        try:
            if lat and lon:
                await bot.send_location(chat_id=admin_id, latitude=lat, longitude=lon)
            await bot.send_message(
                chat_id=admin_id,
                text=admin_text,
                parse_mode="Markdown",
                reply_markup=admin_order_actions_kb(order_id, "pending"),
                disable_web_page_preview=True
            )
        except Exception:
            pass
