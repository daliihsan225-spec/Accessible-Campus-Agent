"""إنشاء قاعدة SQLite من schema.sql وتعبئة جدول standards بالحدود الافتراضية."""
import sqlite3

from . import config


def get_conn(path=None):
    conn = sqlite3.connect(path or config.DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None):
    with get_conn(path) as conn:
        conn.executescript(config.SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.executemany("INSERT OR IGNORE INTO standards VALUES (?,?,?,?,?,?)", config.DEFAULT_STANDARDS)
    return path or config.DB_PATH


if __name__ == "__main__":
    print("تم إنشاء:", init_db())
