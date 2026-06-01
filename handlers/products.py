"""Browse products, view, buy from wallet."""
from telegram import Update
from telegram.ext import ContextTypes, CallbackQueryHandler
from database.db import DB
from utils.helpers import money
from utils.keyboards import inline
from utils.decorators import anti_flood
from services.notifications import notify_staff
from services.rewards import maybe_purchase_reward, mark_active_and_reward

@anti_flood
async def categories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cats = await DB.fetchall("SELECT id, name FROM categories ORDER BY name")
    if not cats:
        text = "🛍 No categories yet. Please check back soon!"
        kb = None
    else:
        text = "🛍 <b>Choose a category:</b>"
        kb = inline([[(c["name"], f"cat:{c['id']}")] for c in cats])
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(text, parse_mode="HTML", reply_markup=kb)
    else:
        await update.message.reply_html(text, reply_markup=kb)

async def list_products(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    cat_id = int(q.data.split(":")[1])
    prods = await DB.fetchall(
        "SELECT id, name, price, stock FROM products WHERE category_id=? AND is_active=1 "
        "ORDER BY id DESC", (cat_id,))
    if not prods:
        await q.edit_message_text("No products in this category.",
            reply_markup=inline([[("⬅ Back", "prod:cats")]])); return
    rows = [[(f"{p['name']} — {money(p['price'])}", f"prod:{p['id']}")] for p in prods]
    rows.append([("⬅ Back", "prod:cats")])
    await q.edit_message_text("Select a product:", reply_markup=inline(rows))

async def product_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    pid = int(q.data.split(":")[1])
    p = await DB.fetchone("SELECT * FROM products WHERE id=? AND is_active=1", (pid,))
    if not p:
        await q.edit_message_text("Product not found."); return
    stock = p["stock"]
    text = (
        f"<b>{p['name']}</b>\n\n{p['description'] or ''}\n\n"
        f"💵 Price: <b>{money(p['price'])}</b>\n"
        f"📦 Stock: {stock}\n"
    )
    kb_rows = []
    if stock > 0:
        kb_rows.append([(f"🛒 Buy for {money(p['price'])}", f"buy:{p['id']}")])
    kb_rows.append([("⬅ Back", f"cat:{p['category_id']}")])
    if p["image_file_id"]:
        try:
            await q.message.reply_photo(p["image_file_id"], caption=text,
                parse_mode="HTML", reply_markup=inline(kb_rows))
            return
        except Exception: pass
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=inline(kb_rows))

async def buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    uid = q.from_user.id
    pid = int(q.data.split(":")[1])
    p = await DB.fetchone("SELECT * FROM products WHERE id=? AND is_active=1", (pid,))
    if not p:
        await q.message.reply_text("Product unavailable."); return
    user = await DB.fetchone("SELECT balance FROM users WHERE user_id=?", (uid,))
    if not user or user["balance"] < p["price"]:
        await q.message.reply_text(
            f"❌ Insufficient balance.\nYou need {money(p['price'])}, "
            f"you have {money(user['balance'] if user else 0)}.\n"
            "Use 💰 Wallet → Add Funds.")
        return
    if p["stock"] <= 0:
        await q.message.reply_text("❌ Out of stock."); return

    # Atomic-ish decrement
    cur = await DB.execute(
        "UPDATE products SET stock = stock - 1 WHERE id=? AND stock > 0", (pid,))
    if cur.rowcount == 0:
        await q.message.reply_text("❌ Out of stock."); return

    await DB.execute(
        "UPDATE users SET balance = balance - ?, total_purchases = total_purchases + ? "
        "WHERE user_id=?", (p["price"], p["price"], uid))
    await DB.execute(
        "INSERT INTO orders(user_id, product_id, product_name, amount, delivery_content) "
        "VALUES (?,?,?,?,?)",
        (uid, pid, p["name"], p["price"], p["delivery_content"] or ""))

    # Deliver
    delivered_text = (
        f"✅ <b>Purchase Successful</b>\n\nProduct: {p['name']}\n"
        f"Paid: {money(p['price'])}\n\n"
        f"📦 <b>Your Delivery</b>:\n<code>{p['delivery_content'] or '(see file)'}</code>"
    )
    await q.message.reply_html(delivered_text)
    if p["delivery_file_id"]:
        try:
            await q.message.reply_document(p["delivery_file_id"])
        except Exception: pass

    await notify_staff(context.bot,
        f"🛍 <b>New Purchase</b>\nUser: <code>{uid}</code>\n"
        f"Product: {p['name']}\nPrice: {money(p['price'])}")

    await mark_active_and_reward(context.bot, uid)
    await maybe_purchase_reward(context.bot, uid)

def callback_handlers():
    return [
        CallbackQueryHandler(categories,     pattern=r"^prod:cats$"),
        CallbackQueryHandler(list_products,  pattern=r"^cat:\d+$"),
        CallbackQueryHandler(product_detail, pattern=r"^prod:\d+$"),
        CallbackQueryHandler(buy,            pattern=r"^buy:\d+$"),
    ]
