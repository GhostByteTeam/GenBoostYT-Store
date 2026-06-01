from telegram import Update
from telegram.ext import ContextTypes
from database.db import DB
from utils.keyboards import main_menu_kb
from utils.decorators import anti_flood
from services.notifications import notify_staff

WELCOME = (
    "👋 Welcome to <b>GenBoost Store</b>!\n\n"
    "Your one-stop digital marketplace for AI prompts, courses, automation kits,"
    " templates and more.\n\nUse the menu below to get started."
)

@anti_flood
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    args = context.args or []
    ref_id = None
    if args:
        try:
            cand = int(args[0])
            if cand != u.id:
                ref_id = cand
        except ValueError:
            pass

    existing = await DB.fetchone("SELECT user_id FROM users WHERE user_id=?", (u.id,))
    if not existing:
        # Validate referrer exists
        if ref_id:
            r = await DB.fetchone("SELECT user_id FROM users WHERE user_id=?", (ref_id,))
            if not r:
                ref_id = None
        await DB.execute(
            "INSERT INTO users(user_id, username, first_name, last_name, referred_by) "
            "VALUES (?,?,?,?,?)",
            (u.id, u.username, u.first_name, u.last_name, ref_id))
        await notify_staff(
            context.bot,
            f"🆕 <b>New User</b>\nID: <code>{u.id}</code>\n"
            f"Name: {u.full_name}\nUsername: @{u.username or '—'}\n"
            f"Referred by: <code>{ref_id or '—'}</code>")
    else:
        await DB.execute(
            "UPDATE users SET username=?, first_name=?, last_name=? WHERE user_id=?",
            (u.username, u.first_name, u.last_name, u.id))

    await update.message.reply_html(WELCOME, reply_markup=main_menu_kb())
