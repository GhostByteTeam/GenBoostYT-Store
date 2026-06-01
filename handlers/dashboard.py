from telegram import Update
from telegram.ext import ContextTypes
from database.db import DB
from utils.helpers import money
from utils.keyboards import main_menu_kb
from utils.decorators import anti_flood

@anti_flood
async def dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    row = await DB.fetchone("SELECT * FROM users WHERE user_id=?", (u.id,))
    if not row:
        await update.message.reply_text("Please press /start first.")
        return
    text = (
        f"👤 <b>{row['first_name'] or ''} {row['last_name'] or ''}</b>\n"
        f"Username: @{row['username'] or '—'}\n"
        f"User ID: <code>{row['user_id']}</code>\n"
        f"Registered: {row['created_at']}\n\n"
        f"💰 Wallet: <b>{money(row['balance'])}</b>\n"
        f"🛒 Total Purchases: {money(row['total_purchases'])}\n"
        f"💵 Total Deposits: {money(row['total_deposits'])}\n"
        f"🎁 Referral Earnings: {money(row['referral_earnings'])}\n"
    )
    await update.message.reply_html(text, reply_markup=main_menu_kb())
