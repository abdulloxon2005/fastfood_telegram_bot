from aiogram import Router, F
from aiogram.types import Message
from database.db import get_user_orders

router = Router()

STATUS_EMOJIS = {
    "pending": "⏳ Kutilmoqda",
    "accepted": "✅ Qabul qilindi",
    "preparing": "👨‍🍳 Tayyorlanmoqda",
    "delivering": "🛵 Yo'lda (Kuryerda)",
    "completed": "🎉 Yetkazib berildi",
    "cancelled": "❌ Bekor qilindi"
}


@router.message(F.text == "📜 Buyurtmalarim")
async def handler_order_history(message: Message):
    orders = await get_user_orders(message.from_user.id, limit=10)

    if not orders:
        await message.answer("📜 Sizda hali buyurtmalar yo'q.")
        return

    await message.answer(f"📜 **Sizning oxirgi {len(orders)} ta buyurtmangiz:**\n", parse_mode="Markdown")

    for order in orders:
        status_str = STATUS_EMOJIS.get(order["status"], order["status"])
        items_str = ""
        for item in order["items"]:
            items_str += f"• {item['name']} - {item['count']} dona\n"

        discount_text = ""
        if order.get('discount_amount') and order['discount_amount'] > 0:
            discount_text = f"\n🎟 Chegirma: -{order['discount_amount']:,.0f} so'm"

        text = (
            f"🆔 **Buyurtma #{order['id']}**\n"
            f"📅 Sana: {order['created_at'][:16]}\n"
            f"📊 Status: **{status_str}**\n\n"
            f"📋 **Taomlar:**\n{items_str}\n"
            f"💰 Jami summa: **{order['total_price']:,.0f} so'm**{discount_text}\n"
            f"🛵 Turi: {order['delivery_type'].title()}\n"
            f"💳 To'lov: {order['payment_type']}"
        )
        await message.answer(text, parse_mode="Markdown")
