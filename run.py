"""
AKA-UKA MARKET — Production Unified Runner
Runs both the Telegram Bot and the Web Server concurrently in a single asynchronous process.

Usage:
    python run.py
"""

import asyncio
import logging
import sys
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN, WEB_PORT
from database.db import init_db
from web_server import create_app
from handlers import start, menu, cart, order, history, admin


async def main():
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - [%(levelname)s] - %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    logger = logging.getLogger("AkaUkaMarket")

    if not BOT_TOKEN:
        logger.error("❌ XATOLIK: .env faylda BOT_TOKEN belgilanmagan!")
        sys.exit(1)

    # 1. Initialize SQLite Database
    logger.info("📦 Ma'lumotlar bazasi initsializatsiya qilinmoqda...")
    await init_db()
    logger.info("✅ Ma'lumotlar bazasi (WAL rejimida) muvaffaqiyatli ishga tushdi!")

    # 2. Setup aiogram Bot & Dispatcher
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN)
    )
    dp = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(menu.router)
    dp.include_router(cart.router)
    dp.include_router(order.router)
    dp.include_router(history.router)
    dp.include_router(admin.router)

    # 3. Setup aiohttp Web Server
    app = create_app()
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=WEB_PORT)
    await site.start()

    print("")
    print("  ╔══════════════════════════════════════════════════════════╗")
    print("  ║         🍔 AKA-UKA MARKET — TIZIM ISHGA TUSHDI          ║")
    print("  ╠══════════════════════════════════════════════════════════╣")
    print(f"  ║  🌐 Veb-sayt:   http://0.0.0.0:{WEB_PORT}                       ║")
    print("  ║  🤖 Telegram:   Bot yangilanishlarni qabul qilmoqda...   ║")
    print("  ║  ⚡ Rejim:      Production (Asinxron + WAL Baza)          ║")
    print("  ║  🛑 To'xtatish: Ctrl + C                                 ║")
    print("  ╚══════════════════════════════════════════════════════════╝")
    print("")

    # 4. Start Polling with graceful cleanup
    try:
        # Delete webhook if previously set to ensure polling works immediately
        await bot.delete_webhook(drop_pending_updates=False)
        await dp.start_polling(bot)
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Tizim to'xtatilmoqda...")
    finally:
        logger.info("🧹 Resurslar tozalanmoqda...")
        await runner.cleanup()
        await bot.session.close()
        logger.info("✅ Barcha jarayonlar xavfsiz yakunlandi.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
