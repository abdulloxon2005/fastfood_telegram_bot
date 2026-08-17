import json
import aiosqlite
from config import DB_PATH, ADMIN_IDS


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL;")
        await db.execute("PRAGMA busy_timeout=5000;")
        await db.execute("PRAGMA synchronous=NORMAL;")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                full_name TEXT,
                phone TEXT,
                language TEXT DEFAULT 'uz',
                is_admin INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                is_active INTEGER DEFAULT 1
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS foods (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                photo_id TEXT,
                is_available INTEGER DEFAULT 1,
                FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE CASCADE
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS cart (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                food_id INTEGER NOT NULL,
                count INTEGER DEFAULT 1,
                FOREIGN KEY (food_id) REFERENCES foods (id) ON DELETE CASCADE
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                items_json TEXT NOT NULL,
                total_price REAL NOT NULL,
                delivery_type TEXT NOT NULL,
                address_text TEXT,
                latitude REAL,
                longitude REAL,
                payment_type TEXT NOT NULL,
                promo_code TEXT,
                discount_amount REAL DEFAULT 0,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS promocodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                discount_amount REAL NOT NULL,
                max_uses INTEGER DEFAULT 100,
                current_uses INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1
            )
        """)

        # Sync config ADMIN_IDS with users table
        for admin_id in ADMIN_IDS:
            await db.execute("""
                INSERT INTO users (telegram_id, full_name, is_admin)
                VALUES (?, ?, 1)
                ON CONFLICT(telegram_id) DO UPDATE SET is_admin = 1
            """, (admin_id, "Admin"))

        await db.commit()


# --- USER FUNCTIONS ---

async def get_user(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def add_or_update_user(telegram_id: int, full_name: str, phone: str = None, is_admin: int = 0):
    async with aiosqlite.connect(DB_PATH) as db:
        is_admin_flag = 1 if telegram_id in ADMIN_IDS else is_admin
        await db.execute("""
            INSERT INTO users (telegram_id, full_name, phone, is_admin)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                full_name = excluded.full_name,
                phone = COALESCE(excluded.phone, users.phone),
                is_admin = CASE WHEN users.is_admin = 1 THEN 1 ELSE excluded.is_admin END
        """, (telegram_id, full_name, phone, is_admin_flag))
        await db.commit()


async def set_user_phone(telegram_id: int, phone: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET phone = ? WHERE telegram_id = ?", (phone, telegram_id))
        await db.commit()


async def get_all_user_ids():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT telegram_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [r[0] for r in rows]


async def get_users_count():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            res = await cursor.fetchone()
            return res[0] if res else 0


# --- CATEGORY FUNCTIONS ---

async def get_categories(active_only: bool = True):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM categories WHERE is_active = 1" if active_only else "SELECT * FROM categories"
        async with db.execute(query) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def add_category(name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("INSERT INTO categories (name) VALUES (?)", (name,))
        await db.commit()
        return cursor.lastrowid


async def delete_category(category_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        await db.execute("DELETE FROM foods WHERE category_id = ?", (category_id,))
        await db.commit()


# --- FOOD FUNCTIONS ---

async def get_foods_by_category(category_id: int, available_only: bool = True):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM foods WHERE category_id = ?"
        if available_only:
            query += " AND is_available = 1"
        async with db.execute(query, (category_id,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def get_food_by_id(food_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM foods WHERE id = ?", (food_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def add_food(category_id: int, name: str, description: str, price: float, photo_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO foods (category_id, name, description, price, photo_id, is_available)
            VALUES (?, ?, ?, ?, ?, 1)
        """, (category_id, name, description, price, photo_id))
        await db.commit()
        return cursor.lastrowid


async def toggle_food_availability(food_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE foods SET is_available = 1 - is_available WHERE id = ?", (food_id,))
        await db.commit()


async def delete_food(food_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM foods WHERE id = ?", (food_id,))
        await db.commit()


# --- CART FUNCTIONS ---

async def get_cart(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT c.id as cart_id, c.food_id, c.count, f.name, f.price, f.photo_id
            FROM cart c
            JOIN foods f ON c.food_id = f.id
            WHERE c.telegram_id = ?
        """, (telegram_id,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def add_to_cart(telegram_id: int, food_id: int, quantity: int = 1):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, count FROM cart WHERE telegram_id = ? AND food_id = ?",
            (telegram_id, food_id)
        ) as cursor:
            existing = await cursor.fetchone()

        if existing:
            new_count = existing[1] + quantity
            if new_count <= 0:
                await db.execute("DELETE FROM cart WHERE id = ?", (existing[0],))
            else:
                await db.execute("UPDATE cart SET count = ? WHERE id = ?", (new_count, existing[0]))
        else:
            if quantity > 0:
                await db.execute(
                    "INSERT INTO cart (telegram_id, food_id, count) VALUES (?, ?, ?)",
                    (telegram_id, food_id, quantity)
                )
        await db.commit()


async def update_cart_item_count(telegram_id: int, food_id: int, new_count: int):
    async with aiosqlite.connect(DB_PATH) as db:
        if new_count <= 0:
            await db.execute("DELETE FROM cart WHERE telegram_id = ? AND food_id = ?", (telegram_id, food_id))
        else:
            await db.execute("UPDATE cart SET count = ? WHERE telegram_id = ? AND food_id = ?", (new_count, telegram_id, food_id))
        await db.commit()


async def clear_cart(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM cart WHERE telegram_id = ?", (telegram_id,))
        await db.commit()


# --- ORDER FUNCTIONS ---

async def create_order(telegram_id: int, items: list, total_price: float, delivery_type: str,
                       address_text: str = None, latitude: float = None, longitude: float = None,
                       payment_type: str = "naqd", promo_code: str = None, discount_amount: float = 0):
    items_json = json.dumps(items, ensure_ascii=False)
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO orders (telegram_id, items_json, total_price, delivery_type, address_text, latitude, longitude, payment_type, promo_code, discount_amount, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
        """, (telegram_id, items_json, total_price, delivery_type, address_text, latitude, longitude, payment_type, promo_code, discount_amount))
        await db.commit()

        # Clear user cart after ordering
        await db.execute("DELETE FROM cart WHERE telegram_id = ?", (telegram_id,))
        await db.commit()

        return cursor.lastrowid


async def get_order_by_id(order_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)) as cursor:
            row = await cursor.fetchone()
            if not row:
                return None
            res = dict(row)
            res["items"] = json.loads(res["items_json"])
            return res


async def get_user_orders(telegram_id: int, limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM orders WHERE telegram_id = ? ORDER BY id DESC LIMIT ?
        """, (telegram_id, limit)) as cursor:
            rows = await cursor.fetchall()
            results = []
            for r in rows:
                item_dict = dict(r)
                item_dict["items"] = json.loads(item_dict["items_json"])
                results.append(item_dict)
            return results


async def update_order_status(order_id: int, status: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        await db.commit()


async def get_order_stats():
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*), COALESCE(SUM(total_price), 0) FROM orders WHERE status = 'completed'") as cursor:
            res = await cursor.fetchone()
            completed_count = res[0] if res else 0
            total_revenue = res[1] if res else 0

        async with db.execute("SELECT COUNT(*) FROM orders") as cursor:
            total_orders = (await cursor.fetchone())[0]

        return {
            "total_orders": total_orders,
            "completed_orders": completed_count,
            "total_revenue": total_revenue
        }


# --- PROMOCODE FUNCTIONS ---

async def add_promocode(code: str, discount_amount: float, max_uses: int = 100):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO promocodes (code, discount_amount, max_uses)
            VALUES (?, ?, ?)
        """, (code.upper().strip(), discount_amount, max_uses))
        await db.commit()
        return cursor.lastrowid


async def check_promocode(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM promocodes
            WHERE code = ? AND is_active = 1 AND current_uses < max_uses
        """, (code.upper().strip(),)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def use_promocode(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE promocodes SET current_uses = current_uses + 1
            WHERE code = ?
        """, (code.upper().strip(),))
        await db.commit()


async def get_promocodes():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM promocodes ORDER BY id DESC") as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]


async def delete_promocode(promo_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM promocodes WHERE id = ?", (promo_id,))
        await db.commit()


async def get_active_orders():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT orders.*, users.full_name, users.phone 
            FROM orders 
            JOIN users ON orders.telegram_id = users.telegram_id 
            WHERE orders.status IN ('pending', 'accepted', 'preparing', 'delivering') 
            ORDER BY orders.id DESC
        """) as cursor:
            rows = await cursor.fetchall()
            results = []
            for r in rows:
                item_dict = dict(r)
                if "items_json" in item_dict and item_dict["items_json"]:
                    try:
                        item_dict["items"] = json.loads(item_dict["items_json"])
                    except json.JSONDecodeError:
                        item_dict["items"] = []
                results.append(item_dict)
            return results


async def get_available_order_years():
    """Returns sorted list of distinct years from orders table. Includes current year as fallback."""
    import datetime
    current_year = datetime.datetime.now().year
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT DISTINCT strftime('%Y', created_at) as yr FROM orders WHERE created_at IS NOT NULL") as cursor:
            rows = await cursor.fetchall()
            years = [int(r[0]) for r in rows if r[0] and r[0].isdigit()]
            if current_year not in years:
                years.append(current_year)
            years.sort(reverse=True)
            return years


async def get_monthly_stats(year: int, month: int):
    """
    Returns monthly statistical breakdown for given year and month:
    - total_orders
    - completed_orders
    - cancelled_orders
    - other_orders
    - total_revenue (from completed orders)
    - total_discounts (from completed orders)
    - products_sold: list of dicts [{name, count, total_sum, price}] sorted by count descending
    """
    month_str = f"{year:04d}-{month:02d}"
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        async with db.execute("""
            SELECT * FROM orders 
            WHERE strftime('%Y-%m', created_at) = ?
            ORDER BY id DESC
        """, (month_str,)) as cursor:
            rows = await cursor.fetchall()
            orders = [dict(r) for r in rows]

        total_orders = len(orders)
        completed_orders = 0
        cancelled_orders = 0
        other_orders = 0
        total_revenue = 0.0
        total_discounts = 0.0
        
        products_map = {}

        for ord in orders:
            status = ord.get("status", "")
            if status == "completed":
                completed_orders += 1
                total_revenue += float(ord.get("total_price") or 0)
                total_discounts += float(ord.get("discount_amount") or 0)

                try:
                    items = json.loads(ord.get("items_json") or "[]")
                except Exception:
                    items = []

                for it in items:
                    name = it.get("name", "Noma'lum taom")
                    cnt = int(it.get("count", 1))
                    price = float(it.get("price", 0))
                    item_total = cnt * price
                    if name not in products_map:
                        products_map[name] = {"name": name, "count": 0, "total_sum": 0.0, "price": price}
                    products_map[name]["count"] += cnt
                    products_map[name]["total_sum"] += item_total
            elif status == "cancelled":
                cancelled_orders += 1
            else:
                other_orders += 1

        products_list = sorted(products_map.values(), key=lambda x: x["count"], reverse=True)

        return {
            "year": year,
            "month": month,
            "total_orders": total_orders,
            "completed_orders": completed_orders,
            "cancelled_orders": cancelled_orders,
            "other_orders": other_orders,
            "total_revenue": total_revenue,
            "total_discounts": total_discounts,
            "products_sold": products_list
        }
