"""Referral reward logic."""
from telegram import Bot
from database.db import DB
from config import (REFERRAL_ACTIVE_THRESHOLD, REFERRAL_ACTIVE_REWARD,
                    REFERRAL_PURCHASE_MIN, REFERRAL_PURCHASE_REWARD)
from services.notifications import notify_staff
from utils.helpers import money

async def _credit(referrer_id: int, amount: float):
    await DB.execute(
        "UPDATE users SET balance = balance + ?, referral_earnings = referral_earnings + ? "
        "WHERE user_id=?", (amount, amount, referrer_id))

async def mark_active_and_reward(bot: Bot, user_id: int):
    """Mark a referred user as active (first deposit/purchase) and trigger
    a $0.30 reward to the referrer for every 15 active referrals."""
    row = await DB.fetchone(
        "SELECT is_active, referred_by FROM users WHERE user_id=?", (user_id,))
    if not row or row["is_active"]:
        return
    await DB.execute("UPDATE users SET is_active=1 WHERE user_id=?", (user_id,))
    ref = row["referred_by"]
    if not ref:
        return
    cnt = (await DB.fetchone(
        "SELECT COUNT(*) AS c FROM users WHERE referred_by=? AND is_active=1",
        (ref,)))["c"]
    if cnt and cnt % REFERRAL_ACTIVE_THRESHOLD == 0:
        # Insert a unique batch row so we never double-pay
        try:
            await DB.execute(
                "INSERT INTO referral_rewards(referrer_id, referred_id, reward_type, amount) "
                "VALUES (?, ?, ?, ?)",
                (ref, user_id, f"active_batch_{cnt}", REFERRAL_ACTIVE_REWARD))
        except Exception:
            return
        await _credit(ref, REFERRAL_ACTIVE_REWARD)
        try:
            await bot.send_message(
                ref,
                f"🎁 Referral bonus! {REFERRAL_ACTIVE_THRESHOLD} active referrals reached.\n"
                f"Credited: {money(REFERRAL_ACTIVE_REWARD)}")
        except Exception:
            pass
        await notify_staff(bot,
            f"🎁 <b>Referral Reward</b>\nReferrer: <code>{ref}</code>\n"
            f"Type: 15-active batch\nAmount: {money(REFERRAL_ACTIVE_REWARD)}")

async def maybe_purchase_reward(bot: Bot, user_id: int):
    """Pay referrer $0.80 once if the referred user's total purchases > $2.00."""
    row = await DB.fetchone(
        "SELECT total_purchases, referred_by FROM users WHERE user_id=?", (user_id,))
    if not row or not row["referred_by"]:
        return
    if row["total_purchases"] < REFERRAL_PURCHASE_MIN:
        return
    ref = row["referred_by"]
    try:
        await DB.execute(
            "INSERT INTO referral_rewards(referrer_id, referred_id, reward_type, amount) "
            "VALUES (?, ?, 'purchase', ?)",
            (ref, user_id, REFERRAL_PURCHASE_REWARD))
    except Exception:
        return  # already paid
    await _credit(ref, REFERRAL_PURCHASE_REWARD)
    try:
        await bot.send_message(
            ref,
            f"🎁 Referral purchase bonus!\nCredited: {money(REFERRAL_PURCHASE_REWARD)}")
    except Exception:
        pass
    await notify_staff(bot,
        f"🎁 <b>Referral Reward</b>\nReferrer: <code>{ref}</code>\n"
        f"Type: purchase\nAmount: {money(REFERRAL_PURCHASE_REWARD)}")
