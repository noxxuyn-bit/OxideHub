from pathlib import Path
from datetime import datetime
import shutil
import sys

main = Path("main.py")
source = main.read_text()

marker = "# OXIDE_MINI_APP_MENU_V1"

if marker in source:
    print("Mini App patch avval qo'shilgan!")
    sys.exit(0)

old_import = (
    "from telebot.types import InlineKeyboardMarkup, "
    "InlineKeyboardButton, BotCommand, BotCommandScopeChat"
)

new_import = (
    "from telebot.types import InlineKeyboardMarkup, "
    "InlineKeyboardButton, BotCommand, BotCommandScopeChat, "
    "MenuButtonWebApp, WebAppInfo"
)

if old_import not in source:
    print("XATO: Import qatori topilmadi.")
    sys.exit(1)

source = source.replace(old_import, new_import, 1)

anchor = 'CHANNEL = os.getenv("CHANNEL_USERNAME", "@oxideIslandUz").strip()'

if anchor not in source:
    print("XATO: CHANNEL qatori topilmadi.")
    sys.exit(1)

source = source.replace(
    anchor,
    anchor + '\nWEB_APP_URL = "https://noxxuyn-bit.github.io/OxideIsland/"',
    1
)

anchor2 = "\ndef run():"

if anchor2 not in source:
    print("XATO: run() funksiyasi topilmadi.")
    sys.exit(1)

patch = '''
    # OXIDE_MINI_APP_MENU_V1
    bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="OXIDE ISLAND",
            web_app=WebAppInfo(url=WEB_APP_URL)
        )
    )
'''

source = source.replace(anchor2, "\n" + patch + "\n\ndef run():", 1)

backup = Path("backups") / (
    "main.py.before_miniapp_" +
    datetime.now().strftime("%Y%m%d_%H%M%S")
)
backup.parent.mkdir(exist_ok=True)
shutil.copy2(main, backup)

main.write_text(source)

print("OXIDE MINI APP PATCH OK")
print("Backup:", backup)
