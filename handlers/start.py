from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext

from database.db import get_user, add_or_update_user, set_user_phone
from keyboards.client_kb import main_menu_kb, phone_request_kb
from states import RegisterState
from config import ADMIN_IDS

router = Router()


@router.message(CommandStart())
async def handler_start(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    full_name = message.from_user.full_name or "Foydalanuvchi"

    user = await get_user(user_id)
    is_admin = user_id in ADMIN_IDS

    if not user or not user.get("phone"):
        await add_or_update_user(user_id, full_name, is_admin=1 if is_admin else 0)
        await message.answer(
            f"Assalomu alaykum, {full_name}! 👋\n\n"
            "FastFood botimizga xush kelibsiz! Botdan foydalanish uchun telefon raqamingizni yuboring:",
            reply_markup=phone_request_kb()
        )
        await state.set_state(RegisterState.phone)
    else:
        await add_or_update_user(user_id, full_name, is_admin=1 if is_admin else 0)
        await message.answer(
            f"Assalomu alaykum, {full_name}! 👋\n"
            "FastFood yetkazib berish xizmatimizga xush kelibsiz!",
            reply_markup=main_menu_kb(is_admin=is_admin)
        )


@router.message(RegisterState.phone, F.contact)
async def handler_register_contact(message: Message, state: FSMContext):
    user_id = message.from_user.id
    phone = message.contact.phone_number
    if not phone.startswith("+"):
        phone = f"+{phone}"

    await set_user_phone(user_id, phone)
    await state.clear()

    is_admin = user_id in ADMIN_IDS
    await message.answer(
        "✅ Muvaffaqiyatli ro'yxatdan o'tdingiz!\n\nPastdagi menyu orqali taomlarni tanlashingiz mumkin:",
        reply_markup=main_menu_kb(is_admin=is_admin)
    )


@router.message(RegisterState.phone)
async def handler_register_text_phone(message: Message, state: FSMContext):
    phone_text = message.text.strip()
    if len(phone_text) >= 9 and (phone_text.isdigit() or phone_text.startswith("+")):
        user_id = message.from_user.id
        await set_user_phone(user_id, phone_text)
        await state.clear()

        is_admin = user_id in ADMIN_IDS
        await message.answer(
            "✅ Muvaffaqiyatli ro'yxatdan o'tdingiz!\n\nPastdagi menyu orqali taomlarni tanlashingiz mumkin:",
            reply_markup=main_menu_kb(is_admin=is_admin)
        )
    else:
        await message.answer(
            "❌ Iltimos, haqiqiy telefon raqamingizni kiriting yoki pastdagi tugmani bosing:",
            reply_markup=phone_request_kb()
        )


@router.message(F.text == "🏠 Asosiy menyu")
async def handler_main_menu_button(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    user = await get_user(user_id)
    is_admin = user_id in ADMIN_IDS

    await message.answer("Bosh menyudasiz:", reply_markup=main_menu_kb(is_admin=is_admin))


@router.message(F.text == "📞 Bog'lanish")
async def handler_contact_info(message: Message):
    text = (
        "📞 **Qo'llab-quvvatlash markazi va Operator:**\n\n"
        "📱 Telefon: +998 90 123 45 67\n"
        "💬 Admin Telegram: @FastFoodAdmin\n"
        "⏰ Ish vaqti: 09:00 - 23:00\n\n"
        "Murojaat va takliflaringiz bo'lsa, xabaringizni yozib qoldirishingiz mumkin!"
    )
    await message.answer(text, parse_mode="Markdown")