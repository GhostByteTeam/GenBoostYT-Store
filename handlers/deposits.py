"""Deposit flow: pick method -> see address/QR -> submit amount + proof."""
from telegram import Update, InputFile
from telegram.ext import (ContextTypes, ConversationHandler, MessageHandler,
                          CallbackQueryHandler, filters)
import io
from database.db import DB
from config import PAYMENT_METHODS
from utils.keyboards import inline
from utils.helpers import qr_png, money
from services.notifications import notify_staff
from services.rewards import mark_active_and_reward

CHOOSING, AWAIT_AMOUNT, AWAIT_PROOF = range(3)

async def start_add_funds(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = [[(m["label"], f"dep:m:{k}")] for k, m in PAYMENT_METHODS.items()]
    rows.append([("⬅ Cancel", "dep:cancel")])
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            "Select a payment method:", reply_markup=inline(rows))
    else:
        await update.message.reply_text("Select a payment method:", reply_markup=inline(rows))
    return CHOOSING

async def chose_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    key = q.data.split(":")[2]
    method = PAYMENT_METHODS[key]
    context.user_data["dep_method"] = key
    addr = method["address"] or "(not configured — contact admin)"
    text = (
        f"<b>{method['label']}</b>\n\n"
        f"Send your deposit to:\n<code>{addr}</code>\n\n"
        "After sending, reply with the <b>USD amount</b> you deposited "
        "(e.g. <code>5.00</code>). You'll be asked for proof next."
    )
    await q.edit_message_text(text, parse_mode="HTML",
        reply_markup=inline([[("⬅ Cancel", "dep:cancel")]]))
    # Send QR for crypto/UID strings
    if method["address"] and key != "stars":
        try:
            await q.message.reply_photo(
                photo=InputFile(io.BytesIO(qr_png(method["address"])), filename="qr.png"),
                caption="QR code for the address above.")
        except Exception:
            pass
    return AWAIT_AMOUNT

async def got_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        amount = float(update.message.text.replace("$", "").strip())
        if amount <= 0: raise ValueError
    except ValueError:
        await update.message.reply_text("Please send a valid positive number (e.g. 5.00).")
        return AWAIT_AMOUNT
    context.user_data["dep_amount"] = amount
    await update.message.reply_text(
        "Now send your <b>Transaction ID</b> as text, or upload a <b>screenshot</b> of the payment.",
        parse_mode="HTML",
        reply_markup=inline([[("⬅ Cancel", "dep:cancel")]]))
    return AWAIT_PROOF

async def got_proof(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    method = context.user_data.get("dep_method")
    amount = context.user_data.get("dep_amount")
    if not method or not amount:
        await update.message.reply_text("Session expired. Use 💰 Wallet → Add Funds.")
        return ConversationHandler.END

    if update.message.photo:
        ref = update.message.photo[-1].file_id
        proof_type = "photo"
    elif update.message.text:
        ref = update.message.text.strip()[:200]
        proof_type = "text"
    else:
        await update.message.reply_text("Please send a TX ID or a screenshot.")
        return AWAIT_PROOF

    try:
        cur = await DB.execute(
            "INSERT INTO deposits(user_id, method, amount, tx_reference, proof_type) "
            "VALUES (?,?,?,?,?)", (uid, method, amount, ref, proof_type))
        dep_id = cur.lastrowid
    except Exception:
        await update.message.reply_text(
            "⚠ This transaction reference was already submitted.")
        return ConversationHandler.END

    await update.message.reply_text(
        f"✅ Deposit #{dep_id} submitted for {money(amount)} via {method}.\n"
        "You'll be notified once an admin approves it.")

    u = update.effective_user
    caption = (
        f"💰 <b>New Deposit #{dep_id}</b>\n"
        f"User: @{u.username or '—'} (<code>{u.id}</code>)\n"
        f"Method: {method}\nAmount: {money(amount)}\n"
        f"Proof: {proof_type}\nRef: <code>{ref[:80]}</code>\n\n"
        f"Admin: <code>/approve {dep_id}</code> or <code>/reject {dep_id} reason</code>"
    )
    if proof_type == "photo":
        from config import STAFF_GROUP_ID
        if STAFF_GROUP_ID:
            try:
                await context.bot.send_photo(STAFF_GROUP_ID, ref, caption=caption, parse_mode="HTML")
            except Exception: pass
    else:
        await notify_staff(context.bot, caption)
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text("Deposit cancelled.")
    else:
        await update.message.reply_text("Deposit cancelled.")
    context.user_data.pop("dep_method", None)
    context.user_data.pop("dep_amount", None)
    return ConversationHandler.END

def conversation():
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(start_add_funds, pattern=r"^wallet:add$")],
        states={
            CHOOSING:     [CallbackQueryHandler(chose_method, pattern=r"^dep:m:")],
            AWAIT_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, got_amount)],
            AWAIT_PROOF:  [MessageHandler((filters.TEXT | filters.PHOTO) & ~filters.COMMAND, got_proof)],
        },
        fallbacks=[CallbackQueryHandler(cancel, pattern=r"^dep:cancel$")],
        per_message=False,
        allow_reentry=True,
    )

# --- Admin deposit actions ---
from utils.decorators import admin_only

@admin_only
async def approve_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /approve <deposit_id>"); return
    dep_id = int(context.args[0])
    dep = await DB.fetchone("SELECT * FROM deposits WHERE id=?", (dep_id,))
    if not dep or dep["status"] != "pending":
        await update.message.reply_text("Deposit not found or already processed."); return
    await DB.execute(
        "UPDATE deposits SET status='approved', reviewed_at=datetime('now') WHERE id=?", (dep_id,))
    await DB.execute(
        "UPDATE users SET balance = balance + ?, total_deposits = total_deposits + ? "
        "WHERE user_id=?", (dep["amount"], dep["amount"], dep["user_id"]))
    await update.message.reply_text(f"✅ Deposit #{dep_id} approved.")
    try:
        await context.bot.send_message(
            dep["user_id"],
            f"✅ Your deposit of {money(dep['amount'])} was approved and added to your wallet.")
    except Exception: pass
    await notify_staff(context.bot,
        f"✅ <b>Deposit Approved</b> #{dep_id} — {money(dep['amount'])} for <code>{dep['user_id']}</code>")
    await mark_active_and_reward(context.bot, dep["user_id"])

@admin_only
async def reject_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /reject <deposit_id> [reason]"); return
    dep_id = int(context.args[0])
    reason = " ".join(context.args[1:]) or "No reason provided"
    dep = await DB.fetchone("SELECT * FROM deposits WHERE id=?", (dep_id,))
    if not dep or dep["status"] != "pending":
        await update.message.reply_text("Deposit not found or already processed."); return
    await DB.execute(
        "UPDATE deposits SET status='rejected', admin_note=?, reviewed_at=datetime('now') "
        "WHERE id=?", (reason, dep_id))
    await update.message.reply_text(f"❌ Deposit #{dep_id} rejected.")
    try:
        await context.bot.send_message(
            dep["user_id"],
            f"❌ Your deposit of {money(dep['amount'])} was rejected.\nReason: {reason}")
    except Exception: pass
    await notify_staff(context.bot,
        f"❌ <b>Deposit Rejected</b> #{dep_id} — <code>{dep['user_id']}</code>\nReason: {reason}")
