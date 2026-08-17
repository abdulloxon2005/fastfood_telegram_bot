from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from database.db import get_cart, add_to_cart, update_cart_item_count, clear_cart
from keyboards.client_kb import cart_inline_kb

router = Router()


async def render_cart_text_and_kb(user_id: int):
    cart_items = await get_cart(user_id)
    if not cart_items:
        return "🛒 **Sizning savatchangiz bo'sh.**\n\nMenyudan xohlagan taomingizni tanlang!", cart_inline_kb([])

    text = "🛒 **Sizning savatchangiz:**\n\n"
    total = 0
    for idx, item in enumerate(cart_items, 1):
        item_total = item['price'] * item['count']
        total += item_total
        text += f"{idx}. **{item['name']}**\n   {item['count']} dona x {item['price']:,.0f} = **{item_total:,.0f} so'm**\n"

    text += f"\n💳 **Jami summa:** **{total:,.0f} so'm**"
    return text, cart_inline_kb(cart_items)


@router.message(F.text == "🛒 Savatcha")
async def handler_show_cart(message: Message):
    text, kb = await render_cart_text_and_kb(message.from_user.id)
    await message.answer(text, parse_mode="Markdown", reply_markup=kb)


@router.callback_query(F.data == "open_cart")
async def handler_open_cart_cb(callback: CallbackQuery):
    text, kb = await render_cart_text_and_kb(callback.from_user.id)
    await callback.message.answer(text, parse_mode="Markdown", reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith("cart_plus_"))
async def handler_cart_plus(callback: CallbackQuery):
    food_id = int(callback.data.split("_")[2])
    await add_to_cart(callback.from_user.id, food_id, quantity=1)
    text, kb = await render_cart_text_and_kb(callback.from_user.id)
    try:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("cart_minus_"))
async def handler_cart_minus(callback: CallbackQuery):
    food_id = int(callback.data.split("_")[2])
    await add_to_cart(callback.from_user.id, food_id, quantity=-1)
    text, kb = await render_cart_text_and_kb(callback.from_user.id)
    try:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("cart_del_"))
async def handler_cart_delete(callback: CallbackQuery):
    food_id = int(callback.data.split("_")[2])
    await update_cart_item_count(callback.from_user.id, food_id, new_count=0)
    text, kb = await render_cart_text_and_kb(callback.from_user.id)
    try:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)
    except Exception:
        pass
    await callback.answer("Mahsulot savatchadan o'chirildi", show_alert=True)


@router.callback_query(F.data == "clear_cart")
async def handler_clear_cart(callback: CallbackQuery):
    await clear_cart(callback.from_user.id)
    text, kb = await render_cart_text_and_kb(callback.from_user.id)
    try:
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=kb)
    except Exception:
        pass
    await callback.answer("Savatcha tozalandi", show_alert=True)
