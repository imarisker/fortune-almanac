import sqlite3, time, secrets
from flask import g
from config import DB_PATH


def get_db():
    """返回请求级别的 SQLite 连接，自动在请求结束时关闭"""
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA synchronous=NORMAL")
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT UNIQUE NOT NULL, birthday TEXT NOT NULL,
            bazi_year INTEGER, bazi_month INTEGER,
            bazi_day INTEGER, bazi_hour INTEGER,
            nickname TEXT DEFAULT '', credits INTEGER DEFAULT 100,
            created_at INTEGER DEFAULT (strftime('%s','now'))
        );
        CREATE TABLE IF NOT EXISTS tokens (
            token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, service TEXT NOT NULL,
            summary TEXT, created_at INTEGER DEFAULT (strftime('%s','now'))
        );
        CREATE TABLE IF NOT EXISTS oracle_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE NOT NULL,
            form_data TEXT NOT NULL,
            report_text TEXT DEFAULT NULL,
            paid INTEGER DEFAULT 0,
            pay_ref TEXT DEFAULT '',
            contact TEXT DEFAULT '',
            created_at INTEGER DEFAULT (strftime('%s','now'))
        );
    """)
    db.executescript("""CREATE TABLE IF NOT EXISTS ip_rate_limits (ip TEXT NOT NULL, ts INTEGER NOT NULL);CREATE INDEX IF NOT EXISTS idx_ipl ON ip_rate_limits(ip,ts);""")
    # Gunicorn starts multiple workers concurrently.  Another worker may add a
    # column after our PRAGMA check, so duplicate-column errors are benign.
    cols = {row[1] for row in db.execute("PRAGMA table_info(oracle_orders)")}
    for column in ('access_token', 'share_token'):
        if column not in cols:
            try:
                db.execute("ALTER TABLE oracle_orders ADD COLUMN %s TEXT DEFAULT ''" % column)
            except sqlite3.OperationalError as exc:
                if 'duplicate column name' not in str(exc).lower():
                    raise
    for row in db.execute("SELECT id, access_token, share_token FROM oracle_orders").fetchall():
        access_token = row['access_token'] or secrets.token_urlsafe(32)
        share_token = row['share_token'] or secrets.token_urlsafe(24)
        db.execute("UPDATE oracle_orders SET access_token=?, share_token=? WHERE id=?",
                   (access_token, share_token, row['id']))
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_oracle_access_token ON oracle_orders(access_token)")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_oracle_share_token ON oracle_orders(share_token)")
    db.commit()
    db.close()


def auth_user(token):
    if not token:
        return None
    return get_db().execute(
        "SELECT u.* FROM tokens t JOIN users u ON t.user_id=u.id WHERE t.token=? AND t.expires>?",
        (token, int(time.time()))
    ).fetchone()
