"""Centralized configuration loaded from .env"""
import os
from dotenv import load_dotenv

load_dotenv()

def _ids(v: str):
    return [int(x.strip()) for x in (v or "").split(",") if x.strip()]

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
BOT_USERNAME = os.getenv("BOT_USERNAME", "GenBoostStoreBot")
ADMIN_IDS = _ids(os.getenv("ADMIN_IDS", ""))
STAFF_GROUP_ID = int(os.getenv("STAFF_GROUP_ID") or 0) or None

BINANCE_UID = os.getenv("BINANCE_UID", "")
USDT_TRC20_ADDRESS = os.getenv("USDT_TRC20_ADDRESS", "")
USDT_BEP20_ADDRESS = os.getenv("USDT_BEP20_ADDRESS", "")
BTC_ADDRESS = os.getenv("BTC_ADDRESS", "")
STARS_USD_VALUE = float(os.getenv("STARS_USD_VALUE", "0.013"))

REFERRAL_ACTIVE_THRESHOLD = int(os.getenv("REFERRAL_ACTIVE_THRESHOLD", "15"))
REFERRAL_ACTIVE_REWARD = float(os.getenv("REFERRAL_ACTIVE_REWARD", "0.30"))
REFERRAL_PURCHASE_MIN = float(os.getenv("REFERRAL_PURCHASE_MIN", "2.00"))
REFERRAL_PURCHASE_REWARD = float(os.getenv("REFERRAL_PURCHASE_REWARD", "0.80"))

DB_PATH = os.getenv("DB_PATH", "genboost.db")

PAYMENT_METHODS = {
    "stars":  {"label": "⭐ Telegram Stars",  "address": "Pay via Telegram Stars invoice"},
    "binance":{"label": "🟡 Binance UID",     "address": BINANCE_UID},
    "trc20":  {"label": "🟢 USDT TRC20",      "address": USDT_TRC20_ADDRESS},
    "bep20":  {"label": "🟡 USDT BEP20",      "address": USDT_BEP20_ADDRESS},
    "btc":    {"label": "₿ Bitcoin",          "address": BTC_ADDRESS},
}
