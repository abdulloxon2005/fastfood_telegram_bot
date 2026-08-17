"""
AKA-UKA MARKET — Web Server
Serves the website and provides API for categories, foods, and Telegram photo proxy.
Uses aiohttp (bundled with aiogram, no extra install needed).

Usage:
    python web_server.py
"""

import os
import json
import aiohttp
import aiosqlite
from aiohttp import web
from config import BOT_TOKEN, DB_PATH, WEB_PORT
from database.db import init_db


# Resolve paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEBSITE_DIR = os.path.join(BASE_DIR, "website")


# ========== API HANDLERS ==========

async def api_categories(request):
    """Return all active categories as JSON."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM categories WHERE is_active = 1") as cursor:
            rows = await cursor.fetchall()
            data = [dict(r) for r in rows]
    return web.json_response(data)


async def api_foods(request):
    """Return all available foods. Optional query param: category_id"""
    category_id = request.query.get("category_id")

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if category_id:
            async with db.execute(
                "SELECT * FROM foods WHERE is_available = 1 AND category_id = ?",
                (int(category_id),)
            ) as cursor:
                rows = await cursor.fetchall()
        else:
            async with db.execute(
                "SELECT * FROM foods WHERE is_available = 1 ORDER BY category_id, id"
            ) as cursor:
                rows = await cursor.fetchall()

        data = [dict(r) for r in rows]
    return web.json_response(data)


async def photo_proxy(request):
    """
    Proxy Telegram photo by file_id.
    GET /photo/{file_id}
    Fetches the file from Telegram servers and streams it back.
    """
    file_id = request.match_info["file_id"]

    if not BOT_TOKEN:
        return web.Response(status=503, text="Bot token not configured")

    try:
        # Step 1: Get file path from Telegram
        tg_api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/getFile?file_id={file_id}"
        async with aiohttp.ClientSession() as session:
            async with session.get(tg_api_url) as resp:
                if resp.status != 200:
                    return web.Response(status=404, text="Photo not found")
                result = await resp.json()

            if not result.get("ok"):
                return web.Response(status=404, text="Photo not found")

            file_path = result["result"]["file_path"]

            # Step 2: Download the actual file
            file_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"
            async with session.get(file_url) as file_resp:
                if file_resp.status != 200:
                    return web.Response(status=404, text="Photo not found")

                content = await file_resp.read()
                content_type = file_resp.content_type or "image/jpeg"

                return web.Response(
                    body=content,
                    content_type=content_type,
                    headers={
                        "Cache-Control": "public, max-age=86400",
                    }
                )
    except Exception as e:
        print(f"Photo proxy error: {e}")
        return web.Response(status=500, text="Internal error")


# ========== STATIC FILE SERVING ==========

async def serve_index(request):
    """Serve the main index.html page."""
    index_path = os.path.join(WEBSITE_DIR, "index.html")
    if os.path.exists(index_path):
        return web.FileResponse(index_path)
    return web.Response(status=404, text="Page not found")


# ========== ON STARTUP ==========

async def on_startup(app):
    """Initialize database on server startup."""
    await init_db()
    print("  Database initialized.")


# ========== APP SETUP ==========

def create_app():
    app = web.Application()

    # Startup hook
    app.on_startup.append(on_startup)

    # API routes
    app.router.add_get("/api/categories", api_categories)
    app.router.add_get("/api/foods", api_foods)

    # Telegram photo proxy
    app.router.add_get("/photo/{file_id}", photo_proxy)

    # Static files (CSS, JS, images)
    app.router.add_static("/static", WEBSITE_DIR, show_index=False)

    # Main page (catch-all)
    app.router.add_get("/", serve_index)

    return app


if __name__ == "__main__":
    print("")
    print("  ==========================================")
    print("    AKA-UKA MARKET - Web Server")
    print(f"    http://localhost:{WEB_PORT}")
    print("    Ctrl+C - to'xtatish")
    print("  ==========================================")
    print("")
    app = create_app()
    web.run_app(app, host="0.0.0.0", port=WEB_PORT, print=None)
