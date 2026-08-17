import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from database.db import init_db

from handlers import start, menu, cart, order, history, admin


async def main():
    logging.basicConfig(level=logging.INFO)

    if not BOT_TOKEN:
        print("❌ XATOLIK: .env faylda BOT_TOKEN belgilanmagan!")
        return

    # Database initialization
    await init_db()
    print("✅ Ma'lumotlar bazasi muvaffaqiyatli ishga tushdi!")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # Include routers
    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(cart.router)
    dp.include_router(order.router)
    dp.include_router(history.router)
    dp.include_router(admin.router)

    print("🤖 FastFood Telegram boti ishga tushdi va buyruqlarni kutilmoqda...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())