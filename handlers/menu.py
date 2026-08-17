from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from database.db import get_categories, get_foods_by_category, get_food_by_id, add_to_cart
from keyboards.client_kb import categories_kb, food_inline_kb

router = Router()


@router.message(F.text == "🍕 Menyu")
async def handler_show_categories(message: Message):
    categories = await get_categories(active_only=True)
    if not categories:
        await message.answer("Hozircha kategoriyalar mavjud emas.")
        return

    await message.answer("Kategoriyani tanlang:", reply_markup=categories_kb(categories))


@router.callback_query(F.data == "back_to_categories")
async def handler_back_categories_cb(callback: CallbackQuery):
    categories = await get_categories(active_only=True)
    if not categories:
        await callback.message.edit_text("Hozircha kategoriyalar mavjud emas.")
        return

    await callback.message.edit_text("Kategoriyani tanlang:", reply_markup=categories_kb(categories))
    await callback.answer()


@router.callback_query(F.data.startswith("cat_"))
async def handler_show_foods(callback: CallbackQuery):
    cat_id = int(callback.data.split("_")[1])
    foods = await get_foods_by_category(cat_id, available_only=True)

    if not foods:
        await callback.answer("Ushbu kategoriyada hozircha taomlar yo'q.", show_alert=True)
        return

    await callback.answer()
    for food in foods:
        text = (
            f"🍔 **{food['name']}**\n\n"
            f"📝 {food['description'] or 'Tavsifi mavjud emas'}\n\n"
            f"💰 Narxi: **{food['price']:,.0f} so'm**"
        )
        if food.get("photo_id"):
            try:
                await callback.message.answer_photo(
                    photo=food["photo_id"],
                    caption=text,
                    parse_mode="Markdown",
                    reply_markup=food_inline_kb(food["id"], count=1)
                )
            except Exception:
                await callback.message.answer(
                    text,
                    parse_mode="Markdown",
                    reply_markup=food_inline_kb(food["id"], count=1)
                )
        else:
            await callback.message.answer(
                text,
                parse_mode="Markdown",
                reply_markup=food_inline_kb(food["id"], count=1)
            )


@router.callback_query(F.data.startswith("qty_plus_"))
async def handler_qty_plus(callback: CallbackQuery):
    parts = callback.data.split("_")
    food_id = int(parts[2])
    count = int(parts[3]) + 1
    if count > 99:
        await callback.answer("Maksimal miqdor: 99 dona", show_alert=True)
        return

    try:
        await callback.message.edit_reply_markup(reply_markup=food_inline_kb(food_id, count=count))
    except Exception:
        pass
    await callback.answer()


@router.callback_query(F.data.startswith("qty_minus_"))
async def handler_qty_minus(callback: CallbackQuery):
    parts = callback.data.split("_")
    food_id = int(parts[2])
    current_count = int(parts[3])
    count = max(1, current_count - 1)

    if count != current_count:
        try:
            await callback.message.edit_reply_markup(reply_markup=food_inline_kb(food_id, count=count))
        except Exception:
            pass
    await callback.answer()


@router.callback_query(F.data.startswith("addcart_"))
async def handler_add_to_cart_cb(callback: CallbackQuery):
    parts = callback.data.split("_")
    food_id = int(parts[1])
    count = int(parts[2])

    food = await get_food_by_id(food_id)
    if not food:
        await callback.answer("Taom topilmadi!", show_alert=True)
        return

    await add_to_cart(callback.from_user.id, food_id, quantity=count)
    await callback.answer(f"✅ {count}x {food['name']} savatchaga qo'shildi!", show_alert=True)


@router.callback_query(F.data == "noop")
async def handler_noop(callback: CallbackQuery):
    await callback.answer()
