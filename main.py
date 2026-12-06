import os
import logging
import html
from datetime import datetime, timezone
import threading
import telebot
from flask import Flask, jsonify

from dotenv import load_dotenv
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, BotCommand, BotCommandScopeChat, MenuButtonWebApp, WebAppInfo

import database as db
from keyboards.main_menu import main_menu, back_menu

load_dotenv(".env", override=True)

TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
CHANNEL = os.getenv("CHANNEL_USERNAME", "@oxideIslandUz").strip()
WEB_APP_URL = "https://noxxuyn-bit.github.io/OxideIsland/"

if not TOKEN or ":" not in TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida noto'g'ri!")

bot = telebot.TeleBot(TOKEN)
db.init_db()
db.init_missions_db()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

admin_states = {}

def is_admin(user_id):
    return user_id == ADMIN_ID

def home(chat_id):
    bot.send_message(
        chat_id,
        "🎮 <b>OXIDE HUB</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "Oxide Survival Island community markazi.\n\n"
        "Kerakli bo'limni tanlang:",
        parse_mode="HTML",
        reply_markup=main_menu()
    )


# OXIDE_MISSIONS_UI_V1
def show_missions(chat_id, user_id):
    today = datetime.now(timezone.utc).date().isoformat()
    xp = db.get_user_xp(user_id)
    level = xp // 100 + 1

    daily_done = db.has_mission_claim(user_id, "daily", today)
    channel_done = db.has_mission_claim(user_id, "channel", "once")

    kb = InlineKeyboardMarkup(row_width=1)

    kb.add(InlineKeyboardButton(
        ("✅ KUNLIK MISSIYA BAJARILDI" if daily_done
         else "🎁 KUNLIK TASHRIF — 10 XP"),
        callback_data="mission:daily",
        style="success" if daily_done else "primary"
    ))

    kb.add(InlineKeyboardButton(
        ("✅ KANAL MISSIYASI BAJARILDI" if channel_done
         else "📢 KANALGA OBUNA — 50 XP"),
        callback_data="mission:channel",
        style="success" if channel_done else "primary"
    ))

    kb.add(
        InlineKeyboardButton(
            "🏆 TOP-10 REYTING",
            callback_data="mission:top",
            style="primary"
        ),
        InlineKeyboardButton(
            "⬅️ BOSH MENYU",
            callback_data="menu:home",
            style="primary"
        )
    )

    bot.send_message(
        chat_id,
        "🎯 <b>OXIDE MISSIONS</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"⭐ XP: <b>{xp}</b>\n"
        f"🏅 LEVEL: <b>{level}</b>\n"
        f"📈 Keyingi level: <b>{100 - xp % 100} XP</b>\n\n"
        "📋 <b>MISSIYALAR</b>\n"
        "🎁 Kunlik tashrif — 10 XP\n"
        "📢 Kanalga obuna — 50 XP\n\n"
        "Mukofotlar faqat tekshiruvdan keyin beriladi.",
        parse_mode="HTML",
        reply_markup=kb
    )

def source_button(message_id):
    kb = InlineKeyboardMarkup()
    username = CHANNEL.lstrip("@")
    kb.add(InlineKeyboardButton(
        "📢 ASL KANALDAGI POST",
        url=f"https://t.me/{username}/{message_id}"
    ))
    return kb

def media_file(message):
    if message.content_type == "photo" and message.photo:
        return message.photo[-1].file_id
    if message.content_type == "video" and message.video:
        return message.video.file_id
    if message.content_type == "document" and message.document:
        return message.document.file_id
    if message.content_type == "animation" and message.animation:
        return message.animation.file_id
    return None

def show_news(chat_id):
    posts = db.latest_news(3)

    if not posts:
        bot.send_message(
            chat_id,
            "📰 Hozircha yangiliklar yo'q.\n"
            "Kanalga yangi post joylangandan keyin shu yerda ko'rinadi.",
            reply_markup=back_menu()
        )
        return

    bot.send_message(
        chat_id,
        "📰 <b>OXIDE NEWS — SO'NGGI 3 YANGILIK</b>",
        parse_mode="HTML"
    )

    for post in posts:
        caption = post["text"] or "📰 Oxide yangiligi"
        caption = caption[:950]

        markup = source_button(post["message_id"])
        kind = post["content_type"]
        fid = post["file_id"]

        try:
            if kind == "photo" and fid:
                bot.send_photo(chat_id, fid, caption=caption,
                               reply_markup=markup)
            elif kind == "video" and fid:
                bot.send_video(chat_id, fid, caption=caption,
                               reply_markup=markup)
            elif kind == "document" and fid:
                bot.send_document(chat_id, fid, caption=caption,
                                  reply_markup=markup)
            elif kind == "animation" and fid:
                bot.send_animation(chat_id, fid, caption=caption,
                                   reply_markup=markup)
            else:
                bot.send_message(
                    chat_id, caption,
                    reply_markup=markup,
                    disable_web_page_preview=False
                )
        except Exception:
            logging.exception("NEWS post yuborilmadi: %s", post["id"])
            bot.send_message(
                chat_id, caption, reply_markup=markup
            )

    bot.send_message(
        chat_id, "━━━━━━━━━━━━━━━━━━\nOXIDE HUB",
        reply_markup=back_menu()
    )

def show_loot(chat_id, limit=30, heading='LOOT KATALOGI'):
    items = db.get_loot(limit)

    if not items:
        bot.send_message(
            chat_id, "🎁 Hozircha loot ma'lumotlari yo'q.",
            reply_markup=back_menu()
        )
        return

    kb = InlineKeyboardMarkup()
    for item in items:
        title = f"🎁 #{item['id']} | {item['server']} | {item['location']}"
        kb.add(InlineKeyboardButton(
            title[:60], callback_data=f"loot:view:{item['id']}"
        ))
    kb.add(InlineKeyboardButton("⬅️ 𝐁𝐎𝐒𝐇 𝐌𝐄𝐍𝐘𝐔", callback_data="menu:home", style="primary"))
    bot.send_message(
        chat_id, f"🎁 <b>{heading}</b>\nKerakli ma'lumotni tanlang:",
        parse_mode="HTML", reply_markup=kb
    )

def show_loot_item(chat_id, item_id):
    item = db.get_loot_by_id(item_id)
    if not item:
        bot.send_message(chat_id, "Loot topilmadi.")
        return

    text = (
        f"🎁 <b>LOOT #{item['id']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🖥 Server: <b>{item['server']}</b>\n"
        f"🗺 Xarita: <b>{item['map_name']}</b>\n"
        f"📍 Joylashuv: <b>{item['location']}</b>\n"
        f"🔐 Eshik kodi: <code>{item['door_code'] or 'Ko‘rsatilmagan'}</code>\n\n"
        f"📝 {item['description'] or 'Izoh yo‘q'}"
    )

    kb = back_menu()
    if item["photo_id"]:
        bot.send_photo(
            chat_id, item["photo_id"], caption=text,
            parse_mode="HTML", reply_markup=kb
        )
    else:
        bot.send_message(
            chat_id, text, parse_mode="HTML", reply_markup=kb
        )

# OXIDE_NEWLOOT_NOTIFY_V1
def notify_new_loot(item_id):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(
        "🎁 KO'RISH",
        callback_data=f"newloot:view:{item_id}",
        style="success"
    ))

    text = (
        "🎁 <b>YANGI LOOT JOYLANDI!</b>\n\n"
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


@bot.message_handler(commands=["start"])
def start(message):
    if message.chat.type == "private":
        db.register_user(
            message.from_user.id,
            message.from_user.first_name or "",
            message.from_user.username or ""
        )
    home(message.chat.id)


@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "📖 OXIDE HUB YORDAM\n\n"
        "/start — Botni boshlash\n"
        "/help — Yordam\n"
        "/info — Bot haqida\n"
        "/profil — Profilim\n"
        "/newloot — Oxirgi 5 ta yangi LOOT"
    )


@bot.message_handler(commands=["info"])
def info_command(message):
    bot.send_message(
        message.chat.id,
        "🎮 OXIDE HUB\n"
        "Oxide Survival Island community boti.\n"
        "📰 Yangiliklar: @oxideIslandUz"
    )


@bot.message_handler(commands=["profil"])
def profile_command(message):
    user = message.from_user
    username = "@" + user.username if user.username else "Mavjud emas"
    bot.send_message(
        message.chat.id,
        "👤 PROFILINGIZ\n"
        f"Ism: {user.first_name or 'Noma’lum'}\n"
        f"Username: {username}\n"
        f"Telegram ID: {user.id}"
    )


@bot.message_handler(commands=["newloot"])
def newloot_command(message):
    show_loot(
        message.chat.id,
        limit=5,
        heading="SO'NGGI 5 TA YANGI LOOT"
    )

@bot.message_handler(commands=["admin"])
def admin(message):
    if not is_admin(message.from_user.id):
        bot.reply_to(message, "⛔ Sizda admin ruxsati yo'q.")
        return

    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("➕ 𝐋𝐎𝐎𝐓 𝐐𝐎'𝐒𝐇𝐈𝐒𝐇", callback_data="admin:addloot", style="success"),
        InlineKeyboardButton("📋 𝐋𝐎𝐎𝐓𝐋𝐀𝐑𝐍𝐈 𝐁𝐎𝐒𝐇𝐐𝐀𝐑𝐈𝐒𝐇", callback_data="admin:listloot", style="primary"),
        InlineKeyboardButton("⬅️ BOSH MENYU", callback_data="menu:home")
    )
    bot.send_message(
        message.chat.id, "🛠 <b>𝐎𝐗𝐈𝐃𝐄 𝐇𝐔𝐁 | 𝐀𝐃𝐌𝐈𝐍</b>\n━━━━━━━━━━━━━━━━━━\n𝐁𝐎𝐒𝐇𝐐𝐀𝐑𝐔𝐕 𝐏𝐀𝐍𝐄𝐋𝐈",
        parse_mode="HTML", reply_markup=kb
    )

@bot.message_handler(commands=["cancel"])
def cancel(message):
    admin_states.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "❌ Amal bekor qilindi.")

@bot.channel_post_handler(
    content_types=["text", "photo", "video", "document", "animation", "audio"]
)
def channel_post(message):
    username = (message.chat.username or "").lower()
    expected = CHANNEL.lstrip("@").lower()

    if username != expected:
        return

    text = message.text or message.caption or ""
    file_id = media_file(message)

    db.save_news(
        message.message_id,
        message.content_type,
        text,
        file_id,
        message.date
    )
    logging.info("Yangi kanal posti saqlandi: %s", message.message_id)

@bot.callback_query_handler(func=lambda c: True)
def callbacks(call):
    data = call.data or ""
    uid = call.from_user.id
    chat_id = call.message.chat.id

    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    if data == "menu:home":
        home(chat_id)

    elif data == "menu:news":
        show_news(chat_id)

    elif data == "menu:loot":
        show_loot(chat_id)

    elif data == "menu:codes":
        items = [x for x in db.get_loot() if x["door_code"]]
        if not items:
            bot.send_message(chat_id, "🔐 Hozircha kodlar mavjud emas.",
                             reply_markup=back_menu())
        else:
            text = "🔐 <b>EShIK KODLARI</b>\n\n"
            for x in items:
                text += (
                    f"🖥 Server: <b>{x['server']}</b>\n"
                    f"📍 Joy: {x['location']}\n"
                    f"🔑 Kod: <code>{x['door_code']}</code>\n\n"
                )
            bot.send_message(chat_id, text[:4000],
                             parse_mode="HTML", reply_markup=back_menu())

    elif data == "menu:maps":
        show_loot(chat_id)

    elif data == "menu:about":
        bot.send_message(
            chat_id,
            "🎮 <b>OXIDE HUB</b>\n"
            "Oxide Survival Island o'yinchilari uchun community bot.\n"
            "📰 NEWS: @oxideIslandUz",
            parse_mode="HTML", reply_markup=back_menu()
        )


    elif data == "menu:missions":
        show_missions(chat_id, uid)

    elif data == "mission:daily":
        today = datetime.now(timezone.utc).date().isoformat()
        claimed, xp = db.claim_mission(uid, "daily", today, 10)
        if claimed:
            bot.send_message(
                chat_id,
                f"✅ Kunlik missiya bajarildi! +10 XP\n⭐ Jami XP: {xp}"
            )
        else:
            bot.send_message(
                chat_id,
                "⏳ Bugungi mukofotni oldingiz. Ertaga qayting!"
            )
        show_missions(chat_id, uid)

    elif data == "mission:channel":
        try:
            member = bot.get_chat_member(CHANNEL, uid)
            subscribed = (
                member.status in ("creator", "administrator", "member")
                or (
                    member.status == "restricted"
                    and getattr(member, "is_member", False)
                )
            )
        except Exception:
            logging.exception("Kanal obunasi tekshirilmadi")
            bot.send_message(
                chat_id,
                "⚠️ Obunani hozir tekshirib bo'lmadi. Keyinroq urinib ko'ring."
            )
            return

        if not subscribed:
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton(
                "📢 KANALGA O'TISH",
                url="https://t.me/" + CHANNEL.lstrip("@")
            ))
            kb.add(InlineKeyboardButton(
                "🔄 QAYTA TEKSHIRISH",
                callback_data="mission:channel"
            ))
            bot.send_message(
                chat_id,
                "📢 Avval @oxideIslandUz kanaliga obuna bo'ling. "
                "Keyin qayta tekshiring.",
                reply_markup=kb
            )
            return

        claimed, xp = db.claim_mission(uid, "channel", "once", 50)
        if claimed:
            bot.send_message(
                chat_id,
                f"🎉 Obuna tasdiqlandi! +50 XP\n⭐ Jami XP: {xp}"
            )
        else:
            bot.send_message(
                chat_id,
                "✅ Bu missiya mukofotini oldin olgansiz."
            )
        show_missions(chat_id, uid)

    elif data == "mission:top":
        rows = db.top_mission_users(10)
        text = "🏆 <b>OXIDE HUB — TOP 10</b>\n━━━━━━━━━━━━━━━━━━\n"
        medals = ["🥇", "🥈", "🥉"]

        if not rows:
            text += "\nHozircha reyting bo'sh."
        else:
            for i, row in enumerate(rows, 1):
                medal = medals[i - 1] if i <= 3 else f"{i}."
                name = html.escape(str(row["first_name"]))[:35]
                text += (
                    f"{medal} <b>{name}</b> — "
                    f"{row['xp']} XP\n"
                )

        kb = InlineKeyboardMarkup()
        kb.add(InlineKeyboardButton(
            "⬅️ MISSIYALARGA QAYTISH",
            callback_data="menu:missions"
        ))
        bot.send_message(
            chat_id, text, parse_mode="HTML", reply_markup=kb
        )

    elif data.startswith("newloot:view:"):
        try:
            show_loot_item(
                chat_id,
                int(data.rsplit(":", 1)[1])
            )
        except ValueError:
            bot.send_message(chat_id, "Noto'g'ri LOOT ID.")

    elif data.startswith("loot:view:"):
        try:
            show_loot_item(chat_id, int(data.rsplit(":", 1)[1]))
        except ValueError:
            pass

    elif data == "admin:addloot":
        if not is_admin(uid):
            return
        admin_states[uid] = {"step": "server", "data": {}}
        bot.send_message(chat_id, "🖥 Server raqamini yuboring. Masalan: #345")

    elif data == "admin:listloot":
        if not is_admin(uid):
            return
        items = db.get_loot()
        if not items:
            bot.send_message(chat_id, "Lootlar hali qo'shilmagan.")
            return
        for item in items:
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton(
                f"🗑 𝐎'𝐂𝐇𝐈𝐑𝐈𝐒𝐇 #{item['id']}", 
                callback_data=f"admin:delete:{item['id']}",
                style="danger"
            ))
            bot.send_message(
                chat_id,
                f"🎁 #{item['id']} | {item['server']} | "
                f"{item['map_name']} | {item['location']}",
                reply_markup=kb
            )

    elif data.startswith("admin:delete:"):
        if not is_admin(uid):
            return
        try:
            item_id = int(data.rsplit(":", 1)[1])
            ok = db.delete_loot(item_id)
            bot.send_message(chat_id, "✅ O'chirildi." if ok else "Topilmadi.")
        except ValueError:
            bot.send_message(chat_id, "Noto'g'ri ID.")

@bot.message_handler(
    func=lambda m: m.from_user and m.from_user.id in admin_states,
    content_types=["text", "photo"]
)
def admin_input(message):
    uid = message.from_user.id
    if not is_admin(uid):
        admin_states.pop(uid, None)
        return

    state = admin_states[uid]
    step = state["step"]
    data = state["data"]

    if step == "photo":
        if message.content_type == "photo":
            data["photo"] = message.photo[-1].file_id
        elif (message.text or "").strip().lower() == "/skip":
            data["photo"] = None
        else:
            bot.reply_to(message, "Rasm yuboring yoki /skip yozing.")
            return

        item_id = db.add_loot(
            data["server"], data["map"], data["location"],
            data["code"], data["description"], data["photo"]
        )
        admin_states.pop(uid, None)

        sent = notify_new_loot(item_id)
        bot.reply_to(
            message,
            "✅ Loot muvaffaqiyatli saqlandi!\n"
            f"📢 Xabarnoma {sent} ta foydalanuvchiga yuborildi."
        )
        return

    if message.content_type != "text":
        bot.reply_to(message, "Iltimos, matn yuboring.")
        return

    value = message.text.strip()
    if not value:
        bot.reply_to(message, "Bo'sh bo'lmasin. Qayta yuboring.")
        return

    if step == "server":
        data["server"] = value
        state["step"] = "map"
        bot.reply_to(message, "🗺 Xarita nomini yuboring:")
    elif step == "map":
        data["map"] = value
        state["step"] = "location"
        bot.reply_to(message, "📍 Joylashuvni yuboring. Masalan: E5")
    elif step == "location":
        data["location"] = value
        state["step"] = "code"
        bot.reply_to(message, "🔐 Eshik kodini yuboring yoki /skip:")
    elif step == "code":
        data["code"] = "" if value.lower() == "/skip" else value
        state["step"] = "description"
        bot.reply_to(message, "📝 Loot haqida izoh yuboring:")
    elif step == "description":
        data["description"] = value
        state["step"] = "photo"
        bot.reply_to(message, "📸 Loot rasmini yuboring yoki /skip:")

def setup_commands():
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



    # OXIDE_MINI_APP_MENU_V1
    bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="OXIDE ISLAND",
            web_app=WebAppInfo(url=WEB_APP_URL)
        )
    )


def run_bot():
    try:
        setup_commands()
        print('Telegram buyruqlari sozlandi!')
    except Exception:
        logging.exception('Buyruqlar menyusini sozlashda xato')
    print("OXIDE HUB ISHGA TUSHDI!")
    print("BOT: @OxideIslandBot")
    print("CHANNEL:", CHANNEL)
    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30,
        allowed_updates=["message", "callback_query", "channel_post"]
    )


app = Flask(__name__)
_bot_thread = None
_bot_lock = threading.Lock()

@app.route("/")
def health():
    return "OXIDE HUB BOT IS ONLINE", 200

@app.route("/health")
def health_check():
    return jsonify({"status": "ok", "bot": "OxideHub"}), 200

def start_bot_once():
    global _bot_thread
    with _bot_lock:
        if _bot_thread is None or not _bot_thread.is_alive():
            _bot_thread = threading.Thread(
                target=run_bot,
                name="oxide-telegram-bot",
                daemon=True
            )
            _bot_thread.start()

# Gunicorn imports this module to start the service.
start_bot_once()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000"))
    )

