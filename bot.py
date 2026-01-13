import telebot
import requests
import csv
import io
import time
import os
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ================= CONFIG =================
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
API_URL = os.getenv("API_URL")
API_KEY = os.getenv("API_KEY")

BUY_USERNAME = "@FindToMyName"

FORCE_CHANNELS = [
    {"name": "Terebox Admin", "username": "@tereboxbotadmin"},
    {"name": "Bot Admins", "username": "@botadminshere"},
    {"name": "Toxic Admin", "username": "@Toxicadminn"}
]
# ========================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ================= STORAGE =================
USERS = set()
USAGE = {}        # user_id -> searches
USER_DATA = {}    # user_id -> data

WAIT_NUM = set()
WAIT_ADD = None
WAIT_REMOVE = None
WAIT_BROADCAST = False

# ================= USER DATA =================
def get_user(uid):
    if uid not in USER_DATA:
        USER_DATA[uid] = {
            "points": 0,
            "searches": 0,
            "referred": False,
            "referrals": 0
        }
    return USER_DATA[uid]

# ================= JOIN CHECK =================
def is_joined(uid):
    for ch in FORCE_CHANNELS:
        try:
            st = bot.get_chat_member(ch["username"], uid).status
            if st not in ("member", "administrator", "creator"):
                return False
        except:
            return False
    return True

def join_keyboard():
    kb = InlineKeyboardMarkup()
    for ch in FORCE_CHANNELS:
        kb.add(
            InlineKeyboardButton(
                f"Join {ch['name']}",
                url=f"https://t.me/{ch['username'][1:]}"
            )
        )
    kb.add(InlineKeyboardButton("✅ Joined", callback_data="check_join"))
    return kb

# ================= MENUS =================
def main_menu(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🔍 Check Number", callback_data="check_num"),
        InlineKeyboardButton("💰 My Points", callback_data="points"),
        InlineKeyboardButton("👥 Refer & Earn", callback_data="refer"),
        InlineKeyboardButton("🏆 Referral Leaderboard", callback_data="ref_lb"),
        InlineKeyboardButton("🛒 Buy Points", url=f"https://t.me/{BUY_USERNAME[1:]}")
    )
    if uid == ADMIN_ID:
        kb.add(InlineKeyboardButton("⚙️ Admin Panel", callback_data="admin"))
    return kb

def admin_panel():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("➕ Add Points", callback_data="ap_add"),
        InlineKeyboardButton("➖ Remove Points", callback_data="ap_remove"),
        InlineKeyboardButton("🏆 Referral Leaderboard", callback_data="ap_ref_lb"),
        InlineKeyboardButton("📊 Stats", callback_data="ap_stats"),
        InlineKeyboardButton("📁 CSV Export", callback_data="ap_csv"),
        InlineKeyboardButton("🏆 Leaderboard", callback_data="ap_lb"),
        InlineKeyboardButton("📢 Broadcast", callback_data="ap_bc")
    )
    return kb

# ================= START =================
@bot.message_handler(commands=["start"])
def start(m):
    uid = m.chat.id
    USERS.add(uid)
    user = get_user(uid)

    # ----- Referral -----
    parts = m.text.split()
    if len(parts) == 2:
        try:
            ref_id = int(parts[1])
            if ref_id != uid and not user["referred"]:
                ref_user = get_user(ref_id)
                ref_user["points"] += 3
                ref_user["referrals"] += 1
                user["referred"] = True
                bot.send_message(ref_id, "🎉 Referral success! +3 points")
        except:
            pass
    # --------------------

    if not is_joined(uid):
        bot.send_message(
            uid,
            "🚫 <b>Join all channels to use this bot</b>",
            reply_markup=join_keyboard()
        )
        return

    bot.send_message(
        uid,
        "✅ <b>Welcome</b>\nChoose an option 👇",
        reply_markup=main_menu(uid)
    )

@bot.callback_query_handler(func=lambda c: c.data == "check_join")
def check_join(c):
    if is_joined(c.from_user.id):
        bot.edit_message_text(
            "✅ Access granted\nSend /start",
            c.message.chat.id,
            c.message.message_id
        )
    else:
        bot.answer_callback_query(c.id, "Join all channels ❌", show_alert=True)

# ================= CALLBACKS =================
@bot.callback_query_handler(func=lambda c: True)
def callbacks(c):
    global WAIT_ADD, WAIT_REMOVE, WAIT_BROADCAST
    uid = c.from_user.id
    user = get_user(uid)

    # -------- USER --------
    if c.data == "check_num":
        WAIT_NUM.add(uid)
        bot.send_message(uid, "📱 Send 10 digit number")

    elif c.data == "points":
        bot.send_message(uid, f"💰 <b>Points:</b> {user['points']}")

    elif c.data == "refer":
        bot.send_message(
            uid,
            f"👥 <b>Refer & Earn</b>\n\n"
            f"+3 points per referral\n\n"
            f"<code>https://t.me/{bot.get_me().username}?start={uid}</code>"
        )

    elif c.data == "ref_lb":
        text = "🏆 <b>Referral Leaderboard</b>\n\n"
        data = sorted(
            USER_DATA.items(),
            key=lambda x: x[1]["referrals"],
            reverse=True
        )[:10]
        if not data:
            text += "No referrals yet"
        else:
            for i, (u, d) in enumerate(data, 1):
                text += f"{i}. <code>{u}</code> → {d['referrals']} refs\n"
        bot.send_message(uid, text)

    # -------- ADMIN --------
    elif c.data == "admin" and uid == ADMIN_ID:
        bot.send_message(uid, "⚙️ <b>Admin Panel</b>", reply_markup=admin_panel())

    elif c.data == "ap_add" and uid == ADMIN_ID:
        WAIT_ADD = uid
        bot.send_message(uid, "Send:\n<code>user_id points</code>")

    elif c.data == "ap_remove" and uid == ADMIN_ID:
        WAIT_REMOVE = uid
        bot.send_message(uid, "Send:\n<code>user_id points</code>")

    elif c.data == "ap_stats" and uid == ADMIN_ID:
        bot.send_message(
            uid,
            f"""📊 <b>Stats</b>

👤 Users: {len(USERS)}
🔍 Searches: {sum(USAGE.values())}
"""
        )

    elif c.data == "ap_lb" and uid == ADMIN_ID:
        text = "🏆 <b>Usage Leaderboard</b>\n\n"
        for i, (u, cnt) in enumerate(
            sorted(USAGE.items(), key=lambda x: x[1], reverse=True), 1
        ):
            text += f"{i}. <code>{u}</code> → {cnt}\n"
        bot.send_message(uid, text or "No data")

    elif c.data == "ap_ref_lb" and uid == ADMIN_ID:
        text = "🏆 <b>Referral Leaderboard</b>\n\n"
        data = sorted(
            USER_DATA.items(),
            key=lambda x: x[1]["referrals"],
            reverse=True
        )[:10]
        if not data:
            text += "No referrals"
        else:
            for i, (u, d) in enumerate(data, 1):
                text += f"{i}. <code>{u}</code> → {d['referrals']} refs\n"
        bot.send_message(uid, text)

    elif c.data == "ap_csv" and uid == ADMIN_ID:
        f = io.StringIO()
        w = csv.writer(f)
        w.writerow(["UserID", "Searches", "Points", "Referrals"])
        for u, d in USER_DATA.items():
            w.writerow([u, USAGE.get(u, 0), d["points"], d["referrals"]])
        f.seek(0)
        bot.send_document(uid, ("users_data.csv", f.read()))

    elif c.data == "ap_bc" and uid == ADMIN_ID:
        WAIT_BROADCAST = True
        bot.send_message(uid, "📢 Send broadcast message")

# ================= TEXT HANDLERS =================
@bot.message_handler(func=lambda m: m.chat.id in WAIT_NUM)
def handle_num(m):
    WAIT_NUM.remove(m.chat.id)
    uid = m.chat.id
    user = get_user(uid)

    if not m.text.isdigit() or len(m.text) != 10:
        bot.send_message(uid, "❌ Invalid number")
        return

    if user["searches"] >= 2:
        if user["points"] < 2:
            bot.send_message(
                uid,
                f"❌ Not enough points\nBuy 👉 {BUY_USERNAME}"
            )
            return
        user["points"] -= 2

    try:
        r = requests.get(API_URL, params={"num": m.text, "key": API_KEY}, timeout=10)
        data = r.json()
    except:
        bot.send_message(uid, "❌ API error")
        return

    user["searches"] += 1
    USAGE[uid] = USAGE.get(uid, 0) + 1

    bot.send_message(
        uid,
        f"📱 <b>Result</b>\n{data}\n\n💰 Points: {user['points']}"
    )

@bot.message_handler(func=lambda m: WAIT_ADD == m.chat.id)
def add_points(m):
    global WAIT_ADD
    WAIT_ADD = None
    try:
        uid, pts = map(int, m.text.split())
        get_user(uid)["points"] += pts
        bot.send_message(m.chat.id, "✅ Points added")
    except:
        bot.send_message(m.chat.id, "❌ Format: user_id points")

@bot.message_handler(func=lambda m: WAIT_REMOVE == m.chat.id)
def remove_points(m):
    global WAIT_REMOVE
    WAIT_REMOVE = None
    try:
        uid, pts = map(int, m.text.split())
        get_user(uid)["points"] -= pts
        bot.send_message(m.chat.id, "✅ Points removed")
    except:
        bot.send_message(m.chat.id, "❌ Format: user_id points")

@bot.message_handler(func=lambda m: WAIT_BROADCAST)
def broadcast(m):
    global WAIT_BROADCAST
    WAIT_BROADCAST = False
    sent = 0
    for u in USERS:
        try:
            bot.send_message(u, m.text)
            sent += 1
        except:
            pass
    bot.send_message(m.chat.id, f"✅ Broadcast sent to {sent} users")

# ================= RUN =================
print("Bot running (FINAL VERSION)...")
while True:
    try:
        bot.polling(none_stop=True, interval=2, timeout=20)
    except Exception as e:
        print("Polling error:", e)
        time.sleep(5)