# GenBoost Store — Telegram Digital Marketplace Bot

A professional, modular Telegram bot for selling digital products (AI prompt packs,
courses, templates, automation kits, source code, etc.) with wallet, deposits,
referrals, support, broadcast and a complete in-Telegram admin panel.

## Features (v1)

- Auto-onboarding on `/start` (Telegram ID, name, username, referral source)
- User dashboard, wallet, orders, referrals, announcements, support, business
- 5 deposit methods (⭐ Stars, 🟡 Binance UID, 🟢 USDT TRC20, 🟡 USDT BEP20, ₿ BTC) — **manual admin approval**
- QR code generation for deposit addresses
- Product catalog with categories, stock, auto-delivery (text / credentials / license / link / file)
- Referral rewards: $0.30 per 15 active referrals, $0.80 once per referred user purchasing > $2
- Support ticketing with admin reply relay
- Staff group notifications for every important event
- Admin panel: stats, users, products wizard, deposits review, broadcast
- Anti-spam, anti-flood, duplicate-deposit & duplicate-referral protection, ban list
- SQLite database (zero config)

## Quick start

```bash
# 1. Install dependencies
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
#   then edit .env (see "Configuration" below)

# 3. Run
python main.py
```

The first run creates `genboost.db` automatically.

## Configuration (.env)

### 1. Bot token — required
- Open Telegram → talk to **@BotFather**
- `/newbot`, follow prompts, copy the token
- Paste it into `BOT_TOKEN=`
- Set `BOT_USERNAME=YourBotUsername` (no `@`, no `https://t.me/`)

### 2. Admins — required
- Find your Telegram user ID via **@userinfobot**
- Put it in `ADMIN_IDS=` (comma-separated for multiple admins)

### 3. Staff group — recommended
- Create a private Telegram group, add your bot, **promote it to admin**
- Add **@RawDataBot** to the group, send any message, it will reveal the group's `id` (negative number like `-1001234567890`)
- Paste it in `STAFF_GROUP_ID=`
- Remove RawDataBot

### 4. Payment methods
For each method, configure the address that will be shown to users:

| Variable | Where to get it | Test by |
|---|---|---|
| `BINANCE_UID` | Binance app → Profile → your UID | Sending yourself via Binance Pay |
| `USDT_TRC20_ADDRESS` | Any TRON wallet (TronLink/Trust) | Sending 1 USDT to the address |
| `USDT_BEP20_ADDRESS` | BSC wallet (MetaMask BNB Smart Chain) | Sending 1 USDT-BEP20 |
| `BTC_ADDRESS` | Any BTC wallet (Electrum, Trust) | Sending a small amount |
| `STARS_USD_VALUE` | Telegram Stars price you use to credit deposits (default 0.013) | — |

The bot displays the address + a QR code. Users submit a TX ID or screenshot;
an admin runs `/approve <id>` (or `/reject <id> reason`) in DM with the bot or in the staff group. On approval the user's wallet is credited automatically.

> Telegram Stars: in v1, Stars deposits are handled the same way as other manual methods. You can later swap in `sendInvoice` for fully native Stars checkout.

### 5. Referral rewards
`REFERRAL_ACTIVE_THRESHOLD`, `REFERRAL_ACTIVE_REWARD`, `REFERRAL_PURCHASE_MIN`,
`REFERRAL_PURCHASE_REWARD` are pre-filled with the spec values ($0.30 / 15 actives, $0.80 / purchase > $2).

## Admin commands

Run in DM with the bot (must be in `ADMIN_IDS`):

```
/admin                       Show admin panel
/stats                       Statistics
/users [query]               List/search users
/setbal <user_id> <amount>   Set wallet balance
/ban <user_id>  /unban <user_id>

/addcat <name>               Add category
/cats                        List categories
/addproduct                  Product wizard
/products                    List products
/setstock <pid> <n>
/toggleproduct <pid>         Enable/disable
/delproduct <pid>

/pending                     Pending deposits
/approve <deposit_id>
/reject  <deposit_id> [reason]

/tickets                     Open support tickets
/reply <ticket_id> <text>

/announce Title | Body       Publish announcement
/broadcast <message>         Send to all users (reply to a media msg to forward it too)
```

## Project structure

```
genboost_store/
├── main.py                 # Entrypoint, wires every handler
├── config.py               # .env loader
├── .env.example
├── requirements.txt
├── database/
│   ├── db.py               # Async SQLite helper
│   └── schema.sql          # Tables
├── handlers/
│   ├── start.py            # /start onboarding + referrals
│   ├── dashboard.py
│   ├── wallet.py
│   ├── deposits.py         # Deposit flow + admin /approve /reject
│   ├── products.py         # Browse + buy
│   ├── orders.py
│   ├── referrals.py
│   ├── announcements.py
│   ├── business.py
│   ├── support.py          # FAQ + ticket relay
│   ├── admin.py            # Panel, stats, product wizard, ...
│   └── broadcast.py
├── services/
│   ├── notifications.py    # Staff group notifier
│   └── rewards.py          # Referral reward logic
└── utils/
    ├── keyboards.py
    ├── decorators.py       # admin_only + anti-flood + ban check
    └── helpers.py          # QR, money formatter, ref link
```

## Troubleshooting

- **`BOT_TOKEN missing`** — copy `.env.example` to `.env` and fill in `BOT_TOKEN`.
- **`/admin` says "Admin only"** — your Telegram ID isn't in `ADMIN_IDS`. Get it from @userinfobot and re-edit `.env`, then restart.
- **No staff notifications** — make sure the bot is in the group AND set as admin, and that `STAFF_GROUP_ID` starts with `-100`.
- **Deposits not approving** — the admin must run `/approve <id>` in DM with the bot, or in the staff group (the bot reads commands there if it's admin).
- **"already submitted" on a deposit** — the TX reference is deduped per user+method. Use a different reference or send a screenshot.
- **Rate limit / flood** — anti-flood throttles to 20 messages per 10s per user. Adjust in `utils/decorators.py` if needed.
- **DB locked** — SQLite is single-writer; for very heavy load migrate to Postgres (the query layer is small enough to swap).

## Production tips

- Run under `systemd` or `supervisord` with `Restart=on-failure`.
- Back up `genboost.db` daily.
- For 10k+ users, consider moving to PostgreSQL (replace the helper in `database/db.py`).
- Set webhook mode (instead of polling) behind a reverse proxy if you have a public HTTPS endpoint.
"# GenBoostYT-Store" 
