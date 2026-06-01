"""GenBoost Store — Telegram Digital Marketplace Bot
Entrypoint. Run with: python main.py
"""
import logging
from telegram import Update
from telegram.ext import (Application, CommandHandler, MessageHandler,
                          CallbackQueryHandler, filters, ContextTypes)

from config import BOT_TOKEN
from database.db import DB

from handlers.start import start_cmd
from handlers.dashboard import dashboard
from handlers.wallet import wallet_menu, wallet_history
from handlers.deposits import (conversation as deposit_conv,
                               approve_cmd, reject_cmd)
from handlers.products import categories as products_menu, callback_handlers as prod_cbs
from handlers.orders import my_orders
from handlers.referrals import referrals
from handlers.announcements import announcements
from handlers.business import business
from handlers.support import (support_menu, show_faq, conversation as support_conv,
                              reply_cmd)
from handlers import admin as admin_h
from handlers.broadcast import broadcast as broadcast_cmd

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("genboost")

# ---- Reply-keyboard text routes ----
TEXT_ROUTES = {
    "🛍 Products": products_menu,
    "💰 Wallet": wallet_menu,
    "📦 Orders": my_orders,
    "🎁 Referrals": referrals,
    "📢 Announcements": announcements,
    "📞 Support": support_menu,
    "💼 Business Deals": business,
    "⚙ Settings": dashboard,
    "🏠 Main Menu": dashboard,
}

async def text_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    h = TEXT_ROUTES.get(update.message.text or "")
    if h:
        await h(update, context)

async def on_error(update, context):
    log.exception("Unhandled error: %s", context.error)

async def post_init(app: Application):
    await DB.connect()
    log.info("Database ready.")

async def post_shutdown(app: Application):
    await DB.close()

def build_app() -> Application:
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN missing. Copy .env.example to .env and fill it in.")
    app = (Application.builder()
           .token(BOT_TOKEN)
           .post_init(post_init)
           .post_shutdown(post_shutdown)
           .build())

    # Conversations FIRST (entry callbacks must be registered before generic catch-alls)
    app.add_handler(deposit_conv())
    app.add_handler(support_conv())
    app.add_handler(admin_h.product_wizard())

    # User commands
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("menu", dashboard))
    app.add_handler(CommandHandler("dashboard", dashboard))

    # Admin commands
    app.add_handler(CommandHandler("admin", admin_h.admin_panel))
    app.add_handler(CommandHandler("stats", admin_h.stats))
    app.add_handler(CommandHandler("users", admin_h.users_cmd))
    app.add_handler(CommandHandler("setbal", admin_h.setbal))
    app.add_handler(CommandHandler("ban", admin_h.ban))
    app.add_handler(CommandHandler("unban", admin_h.unban))
    app.add_handler(CommandHandler("addcat", admin_h.addcat))
    app.add_handler(CommandHandler("cats", admin_h.cats_cmd))
    app.add_handler(CommandHandler("products", admin_h.products_cmd))
    app.add_handler(CommandHandler("delproduct", admin_h.delproduct))
    app.add_handler(CommandHandler("toggleproduct", admin_h.toggleproduct))
    app.add_handler(CommandHandler("setstock", admin_h.setstock))
    app.add_handler(CommandHandler("pending", admin_h.pending))
    app.add_handler(CommandHandler("tickets", admin_h.tickets))
    app.add_handler(CommandHandler("announce", admin_h.announce))
    app.add_handler(CommandHandler("approve", approve_cmd))
    app.add_handler(CommandHandler("reject", reject_cmd))
    app.add_handler(CommandHandler("reply", reply_cmd))
    app.add_handler(CommandHandler("broadcast", broadcast_cmd))

    # Callback routes
    for h in prod_cbs():
        app.add_handler(h)
    app.add_handler(CallbackQueryHandler(wallet_history, pattern=r"^wallet:(deps|buys)$"))
    app.add_handler(CallbackQueryHandler(lambda u,c: wallet_menu(u,c), pattern=r"^wallet:menu$"))
    app.add_handler(CallbackQueryHandler(show_faq, pattern=r"^sup:faq$"))
    app.add_handler(CallbackQueryHandler(support_menu, pattern=r"^sup:menu$"))

    # Generic text routing (reply keyboard buttons) — last
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_router))

    app.add_error_handler(on_error)
    return app

def main():
    app = build_app()
    log.info("Starting GenBoost Store bot (long polling)…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
