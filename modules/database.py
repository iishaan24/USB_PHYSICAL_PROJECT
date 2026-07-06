"""
database.py
Centralized SQLite database handler for USB SecureShield.
Handles schema creation and provides thread-safe access helpers.
Compatible with Python 3.9.
"""

import sqlite3
import os
import threading


DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "database")
USERS_DB = os.path.join(DB_DIR, "users.db")
LOGS_DB = os.path.join(DB_DIR, "usb_logs.db")

_lock = threading.Lock()


def _ensure_dir():
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)


def get_connection(db_path):
    """Return a new sqlite3 connection with foreign keys enabled."""
    _ensure_dir()
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_databases():
    """Create all required tables if they do not already exist."""
    _ensure_dir()

    with _lock:
        # ---------- users.db ----------
        conn = get_connection(USERS_DB)
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('Admin', 'Employee')),
                is_active INTEGER NOT NULL DEFAULT 1,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now')),
                last_login TEXT
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS smtp_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_email TEXT NOT NULL DEFAULT '',
                app_password TEXT NOT NULL DEFAULT '',
                receiver_email TEXT NOT NULL DEFAULT '',
                smtp_server TEXT NOT NULL DEFAULT 'smtp.gmail.com',
                smtp_port INTEGER NOT NULL DEFAULT 587,
                updated_at TEXT
            )
        """)

        cur.execute("PRAGMA table_info(smtp_settings)")
        existing_columns = {row[1] for row in cur.fetchall()}
        smtp_migrations = [
            ("sender_email", "TEXT DEFAULT ''"),
            ("app_password", "TEXT DEFAULT ''"),
            ("receiver_email", "TEXT DEFAULT ''"),
            ("smtp_server", "TEXT DEFAULT 'smtp.gmail.com'"),
            ("smtp_port", "INTEGER DEFAULT 587"),
            ("updated_at", "TEXT"),
        ]
        for column_name, column_definition in smtp_migrations:
            if column_name not in existing_columns:
                cur.execute("ALTER TABLE smtp_settings ADD COLUMN %s %s" % (column_name, column_definition))

        cur.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_folder TEXT,
                theme TEXT DEFAULT 'dark',
                auto_backup INTEGER DEFAULT 0,
                start_with_windows INTEGER DEFAULT 0
            )
        """)

        conn.commit()
        conn.close()

        # ---------- usb_logs.db ----------
        conn = get_connection(LOGS_DB)
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS usb_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_name TEXT,
                vendor_id TEXT,
                product_id TEXT,
                serial_number TEXT,
                event_type TEXT CHECK(event_type IN ('CONNECTED', 'REMOVED')),
                connection_time TEXT,
                removal_time TEXT,
                username TEXT,
                computer_name TEXT,
                trusted INTEGER DEFAULT 0
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS whitelist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vendor_id TEXT NOT NULL,
                product_id TEXT NOT NULL,
                serial_number TEXT,
                device_name TEXT,
                owner TEXT,
                added_on TEXT DEFAULT (datetime('now'))
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                description TEXT,
                username TEXT,
                computer_name TEXT,
                timestamp TEXT DEFAULT (datetime('now'))
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS intruder_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                computer_name TEXT,
                ip_address TEXT,
                failed_count INTEGER,
                snapshot_path TEXT,
                timestamp TEXT DEFAULT (datetime('now'))
            )
        """)

        conn.commit()
        conn.close()


def execute_query(db_path, query, params=(), fetch=False, fetchone=False):
    """
    Execute a parameterized query safely.
    Returns rows if fetch=True/fetchone=True, otherwise returns last row id.
    """
    with _lock:
        conn = get_connection(db_path)
        try:
            cur = conn.cursor()
            cur.execute(query, params)
            if fetch:
                result = cur.fetchall()
            elif fetchone:
                result = cur.fetchone()
            else:
                conn.commit()
                result = cur.lastrowid
            return result
        finally:
            conn.close()
