from pathlib import Path
from datetime import datetime
import tarfile

p = Path("main.py")
code = p.read_text(encoding="utf-8")

changes = [
    (
        """InlineKeyboardButton("➕ LOOT QO'SHISH", callback_data="admin:addloot")""",
        """InlineKeyboardButton("➕ 𝐋𝐎𝐎𝐓 𝐐𝐎'𝐒𝐇𝐈𝐒𝐇", callback_data="admin:addloot", style="success")"""
    ),
    (
        """InlineKeyboardButton("📋 LOOTLARNI BOSHQARISH", callback_data="admin:listloot")""",
        """InlineKeyboardButton("📋 𝐋𝐎𝐎𝐓𝐋𝐀𝐑𝐍𝐈 𝐁𝐎𝐒𝐇𝐐𝐀𝐑𝐈𝐒𝐇", callback_data="admin:listloot", style="primary")"""
    ),
    (
        """InlineKeyboardButton("⬅️ BOSH MENYU", callback_data="menu:home")""",
        """InlineKeyboardButton("⬅️ 𝐁𝐎𝐒𝐇 𝐌𝐄𝐍𝐘𝐔", callback_data="menu:home", style="primary")"""
    ),
    (
        """f"🗑 O'CHIRISH #{item['id']}", """.rstrip(),
        """f"🗑 𝐎'𝐂𝐇𝐈𝐑𝐈𝐒𝐇 #{item['id']}", """
    ),
    (
        """callback_data=f"admin:delete:{item['id']}" """.rstrip(),
        """callback_data=f"admin:delete:{item['id']}", style="danger")"""
    ),
    (
        """ "🛠 <b>OXIDE HUB ADMIN PANEL</b>",""".lstrip(),
        """ "🛠 <b>𝐎𝐗𝐈𝐃𝐄 𝐇𝐔𝐁 | 𝐀𝐃𝐌𝐈𝐍</b>\\n━━━━━━━━━━━━━━━━━━\\n𝐁𝐎𝐒𝐇𝐐𝐀𝐑𝐔𝐕 𝐏𝐀𝐍𝐄𝐋𝐈",""".lstrip()
    ),
]

# Avval barcha eski matnlar mavjudligini tekshirish
for old, new in changes:
    if old not in code:
        print("TOPILMADI:", repr(old))
        raise SystemExit("TO'XTADI: main.py o'zgartirilmadi.")

# Backup
backup = Path("backups") / (
    f"pre_admin_{datetime.now():%Y%m%d_%H%M%S}.tar.gz"
)
with tarfile.open(backup, "w:gz") as tar:
    tar.add("main.py")

for old, new in changes:
    code = code.replace(old, new, 1)

p.write_text(code, encoding="utf-8")

print("ADMIN DESIGN PATCH: OK")
print("BACKUP:", backup)
