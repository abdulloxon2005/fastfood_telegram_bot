#!/bin/bash
# ==========================================
# AKA-UKA MARKET — VPS 1-Click Setup Script
# For Ubuntu 20.04 / 22.04 / 24.04 LTS
# ==========================================

set -e

echo "🚀 AKA-UKA MARKET tizimini serverga o'rnatish boshlandi..."

# 1. Update system packages
echo "📦 Tizim paketlari yangilanmoqda..."
apt update && apt upgrade -y
apt install -y python3 python3-pip python3-venv git curl ufw

# 2. Setup firewall
echo "🛡 Firewall sozlanmoqda (Port 8080 va SSH)..."
ufw allow 22/tcp || true
ufw allow 8080/tcp || true
ufw --force enable || true

# 3. Create virtual environment
echo "🐍 Python virtual muhit yaratilmoqda..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi

# 4. Install dependencies
echo "📥 Kutubxonalar o'rnatilmoqda..."
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

# 5. Check .env file
if [ ! -f ".env" ]; then
    echo "⚠️ .env fayli topilmadi. .env.example dan nusxa olinmoqda..."
    cp .env.example .env
    echo "❗ Iltimos, .env faylini ochib BOT_TOKEN va ADMIN_IDS ni to'ldiring: nano .env"
fi

# 6. Install systemd service
echo "⚙️ Systemd servisi o'rnatilmoqda..."
CURRENT_DIR=$(pwd)
sed -i "s|/root/fastfood_bot|$CURRENT_DIR|g" fastfood.service
cp fastfood.service /etc/systemd/system/fastfood.service
systemctl daemon-reload
systemctl enable fastfood.service
systemctl restart fastfood.service

echo ""
echo "============================================================"
echo "🎉 AKA-UKA MARKET TIZIMI SERVERGA MUVAFFAQIYATLI O'RNATILDI!"
echo "============================================================"
echo ""
echo "📊 Servis holatini ko'rish:    systemctl status fastfood"
echo "📜 Jonli loglarni ko'rish:     journalctl -u fastfood -f"
echo "🔄 Qayta ishga tushirish:      systemctl restart fastfood"
echo "🛑 To'xtatish:                 systemctl stop fastfood"
echo ""
echo "🌐 Veb-sayt manzili: http://<SERVER_IP>:8080"
echo "============================================================"
