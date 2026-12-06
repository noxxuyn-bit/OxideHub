from pathlib import Path
from datetime import datetime
import py_compile

p = Path("main.py")
original = p.read_text()
code = original

def replace_once(old, new, label):
    global code
    n = code.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: {n} ta mos joy topildi, 1 ta kerak")
    code = code.replace(old, new, 1)

# Telegram command imports
replace_once(
    "from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton",
    "from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, BotCommand, BotCommandScopeChat",
    "imports"
)

# LOOT listing limit and heading
replace_once(
    "def show_loot(chat_id):\n    items = db.get_loot()",
    "def show_loot(chat_id, limit=30, heading='LOOT KATALOGI'):\n    items = db.get_loot(limit)",
    "show_loot"
)

replace_once(
    '"🎁 <b>LOOT KATALOGI</b>\\nKerakli ma\'lumotni tanlang:"',
    'f"🎁 <b>{heading}</b>\\nKerakli ma\'lumotni tanlang:"',
    "loot heading"
)

# Add public commands
old_start = '''@bot.message_handler(commands=["start"])
def start(message):
    home(message.chat.id)
'''

new_start = '''@bot.message_handler(commands=["start"])
def start(message):
    home(message.chat.id)


@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "📖 OXIDE HUB YORDAM\\n\\n"
        "/start — Botni boshlash\\n"
        "/help — Yordam\\n"
        "/info — Bot haqida\\n"
        "/profil — Profilim\\n"
        "/newloot — Oxirgi 5 ta yangi LOOT"
    )


@bot.message_handler(commands=["info"])
def info_command(message):
    bot.send_message(
        message.chat.id,
        "🎮 OXIDE HUB\\n"
        "Oxide Survival Island community boti.\\n"
        "📰 Yangiliklar: @oxideIslandUz"
    )


@bot.message_handler(commands=["profil"])
def profile_command(message):
    user = message.from_user
    username = "@" + user.username if user.username else "Mavjud emas"
    bot.send_message(
        message.chat.id,
        "👤 PROFILINGIZ\\n"
        f"Ism: {user.first_name or 'Noma’lum'}\\n"
        f"Username: {username}\\n"
        f"Telegram ID: {user.id}"
    )


@bot.message_handler(commands=["newloot"])
def newloot_command(message):
    show_loot(
        message.chat.id,
        limit=5,
        heading="SO'NGGI 5 TA YANGI LOOT"
    )
'''

replace_once(old_start, new_start, "public commands")

# Register separate command menus for public and admin
setup_code = '''def setup_commands():
    public_commands = [
        BotCommand("start", "Botni boshlash"),
        BotCommand("help", "Yordam"),
        BotCommand("info", "Bot haqida"),
        BotCommand("profil", "Profilim"),
        BotCommand("newloot", "Oxirgi 5 ta yangi LOOT"),
    ]
    bot.set_my_commands(public_commands)

    if ADMIN_ID:
        admin_commands = public_commands + [
            BotCommand("admin", "Admin panel"),
        ]
        bot.set_my_commands(
            admin_commands,
            scope=BotCommandScopeChat(chat_id=ADMIN_ID)
        )


'''

replace_once("def run():\n", setup_code + "def run():\n", "setup function")

replace_once(
    "def run():\n    print(",
    "def run():\n"
    "    try:\n"
    "        setup_commands()\n"
    "        print('Telegram buyruqlari sozlandi!')\n"
    "    except Exception:\n"
    "        logging.exception('Buyruqlar menyusini sozlashda xato')\n"
    "    print(",
    "run setup"
)

# Backup before writing
backup_dir = Path("backups")
backup_dir.mkdir(exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = backup_dir / f"main.py.before_commands_{stamp}"
backup.write_text(original)

p.write_text(code)

try:
    py_compile.compile("main.py", doraise=True)
except Exception:
    p.write_text(original)
    raise

print("OXIDE COMMANDS PATCH OK")
print("Backup:", backup)
print("main.py syntax: OK")
