# 🚀 AKA-UKA MARKET — Serverga O'rnatish va Ishga Tushirish Qo'llanmasi

Ushbu qo'llanma orqali loyihani istalgan **Linux VPS serverga (Ubuntu 20.04 / 22.04 / 24.04)** bir necha daqiqada o'rnatib, 24/7 rejimida uzluksiz ishlatishingiz mumkin.

---

## 🛠 1-USUL: Avtomatlashtirilgan 1-Click O'rnatish (Tavsiya etiladi)

Serverga SSH orqali kiring va loyiha papkasida quyidagi buyruqlarni bajaring:

```bash
# 1. Loyiha papkasiga o'ting
cd fastfood_bot/fastfood_zakaz_bot

# 2. Skriptga ruxsat bering va ishga tushiring
chmod +x deploy.sh
./deploy.sh
```

`deploy.sh` skripti quyidagilarni avtomatik bajaradi:
1. Python va kerakli tizim paketlarini o'rnatadi
2. `venv` virtual muhit yaratadi va `requirements.txt` kutubxonalarini o'rnatadi
3. Server xavfsizlik devorida (Firewall) 8080 portni ochadi
4. `systemd` servisini o'rnatadi va avtomatik yoqadi (server o'chib yonsa ham o'zi qayta ishga tushadi)

---

## 🐳 2-USUL: Docker orqali ishga tushirish

Serveringizda Docker o'rnatilgan bo'lsa:

```bash
# Fon rejimida ishga tushirish
docker compose up -d --build

# Loglarni ko'rish
docker compose logs -f

# To'xtatish
docker compose down
```

---

## ⚙️ 3-USUL: Qo'lda (Manual) Ishga tushirish

### 1. Kutubxonalarni o'rnatish:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. .env faylni sozlash:
```bash
nano .env
```
Fayl ichiga bot tokeningiz va admin IDingizni kiriting:
```ini
BOT_TOKEN=8538063362:AAF1vv7NT1ipeP5P98o7xfvT9wJHdm8JBfw
ADMIN_IDS=6482193215
BOT_USERNAME=sinovzakaz_bot
WEB_PORT=8080
DB_PATH=fastfood.db
```

### 3. Bitta buyruq bilan Bot va Saytni birgalikda yurgizish:
```bash
python run.py
```
> `python run.py` buyrug'i bir vaqtning o'zida ham **Telegram Botni**, ham **Veb-saytni** bitta asinxron jarayonda xavfsiz va tezkor yurgizadi.

---

## 📊 Servis Boshqaruvi Buyruqlari (Systemd)

| Buyruq | Vazifasi |
|---|---|
| `systemctl status fastfood` | Tizim ishlayotganini va holatini tekshirish |
| `systemctl restart fastfood` | Bot va saytni qayta ishga tushirish |
| `systemctl stop fastfood` | Bot va saytni to'xtatish |
| `journalctl -u fastfood -f` | Jonli xatolar va buyurtmalar logini ko'rish |

---

## 🌐 Saytga kirish

Serveringizning IP manzili orqali kiring:
`http://<SIZNING_SERVER_IP>:8080`

Masalan: `http://194.163.150.88:8080`
