from pathlib import Path
from datetime import datetime
import py_compile

main = Path("main.py")
database = Path("database.py")
old_main = main.read_text()
old_db = database.read_text()
m = old_main
d = old_db

def rep(src, old, new, name):
    n = src.count(old)
    if n != 1:
        raise RuntimeError(f"{name}: {n} ta mos joy topildi")
    return src.replace(old, new, 1)

if "OXIDE_NEWLOOT_NOTIFY_V1" in m or "OXIDE_USER_SUBSCRIBERS_V1" in d:
    raise RuntimeError("Patch avval qo'llangan ko'rinadi. To'xtatildi.")

# Database: userlarni saqlash
d += '''

# OXIDE_USER_SUBSCRIBERS_V1
def register_user(user_id, first_name="", username=""):
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS bot_users(
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        c.execute("""
            INSERT INTO bot_users(user_id, first_name, username)
            VALUES(?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET
                first_name=excluded.first_name,
                username=excluded.username
        """, (user_id, first_name, username))


def get_user_ids():
    with connect() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS bot_users(
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        rows = c.execute(
            "SELECT user_id FROM bot_users"
        ).fetchall()
        return [row["user_id"] for row in rows]
'''

# /start bosgan foydalanuvchini ro'yxatga olish
m = rep(
    m,
    '''@bot.message_handler(commands=["start"])
def start(message):
    home(message.chat.id)
''',
    '''@bot.message_handler(commands=["start"])
def start(message):
    if message.chat.type == "private":
        db.register_user(
            message.from_user.id,
            message.from_user.first_name or "",
            message.from_user.username or ""
        )
    home(message.chat.id)
''',
    "start registration"
)

# Yangi loot haqida xabar yuborish funksiyasi
notify_function = '''# OXIDE_NEWLOOT_NOTIFY_V1
def notify_new_loot(item_id):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(
        "🎁 KO'RISH",
        callback_data=f"newloot:view:{item_id}",
        style="success"
    ))

    text = (
        "🎁 <b>YANGI LOOT JOYLANDI!</b>\\n\\n"
        "Yangi loot joylandi, ko'rishingiz mumkin 🏝️✅"
    )

    sent = 0
    for user_id in db.get_user_ids():
        try:
            bot.send_message(
                user_id,
                text,
                parse_mode="HTML",
                reply_markup=kb
            )
            sent += 1
        except Exception:
            logging.warning(
                "Xabarnoma yuborilmadi: user_id=%s",
                user_id
            )

    return sent


'''

m = rep(
    m,
    '@bot.message_handler(commands=["start"])',
    notify_function + '@bot.message_handler(commands=["start"])',
    "notification function"
)

# Tugma aynan yangi lootni ochadi
m = rep(
    m,
    '    elif data.startswith("loot:view:"):\n',
    '''    elif data.startswith("newloot:view:"):
        try:
            show_loot_item(
                chat_id,
                int(data.rsplit(":", 1)[1])
            )
        except ValueError:
            bot.send_message(chat_id, "Noto'g'ri LOOT ID.")

    elif data.startswith("loot:view:"):
''',
    "newloot callback"
)

# Loot saqlangandan keyin xabar tarqatish
m = rep(
    m,
    '''        db.add_loot(
            data["server"], data["map"], data["location"],
            data["code"], data["description"], data["photo"]
        )
        admin_states.pop(uid, None)
        bot.reply_to(message, "✅ Loot muvaffaqiyatli saqlandi!")
        return
''',
    '''        item_id = db.add_loot(
            data["server"], data["map"], data["location"],
            data["code"], data["description"], data["photo"]
        )
        admin_states.pop(uid, None)

        sent = notify_new_loot(item_id)
        bot.reply_to(
            message,
            "✅ Loot muvaffaqiyatli saqlandi!\\n"
            f"📢 Xabarnoma {sent} ta foydalanuvchiga yuborildi."
        )
        return
''',
    "loot broadcast"
)

# Backup va yozish
backup_dir = Path("backups")
backup_dir.mkdir(exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_main = backup_dir / f"main.py.before_notify_{stamp}"
backup_db = backup_dir / f"database.py.before_notify_{stamp}"

backup_main.write_text(old_main)
backup_db.write_text(old_db)

try:
    main.write_text(m)
    database.write_text(d)
    py_compile.compile("main.py", doraise=True)
    py_compile.compile("database.py", doraise=True)
except Exception:
    main.write_text(old_main)
    database.write_text(old_db)
    raise

print("OXIDE NEWLOOT NOTIFICATION PATCH OK")
print("Backup:", backup_main)
print("Backup:", backup_db)
print("MAIN + DATABASE SYNTAX OK")
