import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "database" / "oxide.db"

def connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS news(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message_id INTEGER UNIQUE,
            content_type TEXT,
            text TEXT,
            file_id TEXT,
            created_at INTEGER
        )""")
        c.execute("""
        CREATE TABLE IF NOT EXISTS loot(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            server TEXT NOT NULL,
            map_name TEXT,
            location TEXT,
            door_code TEXT,
            description TEXT,
            photo_id TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")

def save_news(message_id, content_type, text, file_id, created_at):
    with connect() as c:
        c.execute("""
        INSERT OR REPLACE INTO news
        (message_id,content_type,text,file_id,created_at)
        VALUES(?,?,?,?,?)
        """, (message_id, content_type, text, file_id, created_at))

def latest_news(limit=3):
    with connect() as c:
        return c.execute(
            "SELECT * FROM news ORDER BY message_id DESC LIMIT ?",
            (limit,)
        ).fetchall()

def add_loot(server, map_name, location, code, description, photo):
    with connect() as c:
        cur = c.execute("""
        INSERT INTO loot(server,map_name,location,door_code,description,photo_id)
        VALUES(?,?,?,?,?,?)
        """, (server,map_name,location,code,description,photo))
        return cur.lastrowid

def get_loot(limit=30):
    with connect() as c:
        return c.execute(
            "SELECT * FROM loot ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()

def get_loot_by_id(item_id):
    with connect() as c:
        return c.execute(
            "SELECT * FROM loot WHERE id=?", (item_id,)
        ).fetchone()

def delete_loot(item_id):
    with connect() as c:
        cur = c.execute("DELETE FROM loot WHERE id=?", (item_id,))
        return cur.rowcount > 0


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


# OXIDE_MISSIONS_SYSTEM_V1
def init_missions_db():
    with connect() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS mission_xp(
            user_id INTEGER PRIMARY KEY,
            xp INTEGER NOT NULL DEFAULT 0
        )""")
        c.execute("""
        CREATE TABLE IF NOT EXISTS mission_claims(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            mission_key TEXT NOT NULL,
            claim_period TEXT NOT NULL,
            xp INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, mission_key, claim_period)
        )""")

def get_user_xp(user_id):
    with connect() as c:
        row = c.execute(
            "SELECT xp FROM mission_xp WHERE user_id=?",
            (user_id,)
        ).fetchone()
        return int(row["xp"]) if row else 0

def has_mission_claim(user_id, mission_key, period):
    with connect() as c:
        row = c.execute("""
            SELECT 1 FROM mission_claims
            WHERE user_id=? AND mission_key=? AND claim_period=?
        """, (user_id, mission_key, period)).fetchone()
        return row is not None

def claim_mission(user_id, mission_key, period, reward):
    with connect() as c:
        try:
            c.execute("""
                INSERT INTO mission_claims
                (user_id, mission_key, claim_period, xp)
                VALUES(?,?,?,?)
            """, (user_id, mission_key, period, reward))
        except sqlite3.IntegrityError:
            row = c.execute(
                "SELECT xp FROM mission_xp WHERE user_id=?",
                (user_id,)
            ).fetchone()
            return False, int(row["xp"]) if row else 0

        c.execute("""
            INSERT INTO mission_xp(user_id, xp)
            VALUES(?,?)
            ON CONFLICT(user_id) DO UPDATE SET
                xp = mission_xp.xp + excluded.xp
        """, (user_id, reward))

        row = c.execute(
            "SELECT xp FROM mission_xp WHERE user_id=?",
            (user_id,)
        ).fetchone()
        return True, int(row["xp"])

def top_mission_users(limit=10):
    with connect() as c:
        return c.execute("""
            SELECT x.user_id, x.xp,
                   COALESCE(NULLIF(u.first_name,''), 'Foydalanuvchi')
                   AS first_name
            FROM mission_xp x
            LEFT JOIN bot_users u ON u.user_id=x.user_id
            ORDER BY x.xp DESC, x.user_id ASC
            LIMIT ?
        """, (limit,)).fetchall()
