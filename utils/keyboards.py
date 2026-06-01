from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton

def main_menu_kb() -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton("🛍 Products"), KeyboardButton("💰 Wallet")],
        [KeyboardButton("📦 Orders"), KeyboardButton("🎁 Referrals")],
        [KeyboardButton("📢 Announcements"), KeyboardButton("📞 Support")],
        [KeyboardButton("💼 Business Deals"), KeyboardButton("⚙ Settings")],
        [KeyboardButton("🏠 Main Menu")],
    ]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)

def back_kb(callback="back:main") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Back", callback_data=callback)]])

def inline(rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(text, callback_data=cb) for text, cb in row] for row in rows
    ])
