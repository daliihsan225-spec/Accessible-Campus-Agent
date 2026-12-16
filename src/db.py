"""إنشاء قاعدة SQLite من schema.sql وتعبئة standards. للبيانات التجريبية:  python -m src.db --seed"""
import sqlite3
import sys

from . import config


def get_conn(path=None):
    conn = sqlite3.connect(path or config.DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None, seed=False):
    conn = get_conn(path)
    try:
        with conn:
            conn.executescript(config.SCHEMA_PATH.read_text(encoding="utf-8"))
            conn.executemany("INSERT OR IGNORE INTO standards VALUES (?,?,?,?,?,?)", config.DEFAULT_STANDARDS)
            if seed:
                conn.executescript((config.ROOT / "data" / "seed_demo.sql").read_text(encoding="utf-8"))
    finally:
        conn.close()
    return path or config.DB_PATH


if __name__ == "__main__":
    print("تم إنشاء:", init_db(seed="--seed" in sys.argv))
