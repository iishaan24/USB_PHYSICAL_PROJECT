"""
logger.py
Unified logging system: writes to SQLite (system_logs table), a rolling
text log file, and a CSV log file, so records are available in multiple
formats for reporting and auditing.
"""

import os
import csv
import socket
import getpass
import logging
from datetime import datetime

from modules.database import LOGS_DB, execute_query

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
TEXT_LOG_FILE = os.path.join(LOG_DIR, "activity.log")
CSV_LOG_FILE = os.path.join(LOG_DIR, "activity.csv")

if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# Standard python logging for the text log file
logging.basicConfig(
    filename=TEXT_LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def get_computer_name():
    try:
        return socket.gethostname()
    except Exception:
        return "UNKNOWN-PC"


def _ensure_csv_header():
    if not os.path.exists(CSV_LOG_FILE):
        with open(CSV_LOG_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Timestamp", "EventType", "Description", "Username", "ComputerName"])


def log_event(event_type, description, username=None):
    """
    Record an event across SQLite, text log, and CSV log.

    Common event_type values:
    Login Success, Login Failed, USB Enabled, USB Disabled, Registry Changed,
    Wrong Password, Snapshot Taken, USB Inserted, USB Removed,
    Whitelist Accepted, Whitelist Rejected, Report Generated, Email Sent
    """
    username = username or getpass.getuser()
    computer_name = get_computer_name()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # SQLite
    try:
        execute_query(
            LOGS_DB,
            "INSERT INTO system_logs (event_type, description, username, computer_name, timestamp) "
            "VALUES (?, ?, ?, ?, ?)",
            (event_type, description, username, computer_name, timestamp),
        )
    except Exception as e:
        logging.error("Failed to write log to database: %s", e)

    # Text log
    try:
        logging.info("[%s] %s | user=%s | pc=%s", event_type, description, username, computer_name)
    except Exception:
        pass

    # CSV log
    try:
        _ensure_csv_header()
        with open(CSV_LOG_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, event_type, description, username, computer_name])
    except Exception as e:
        logging.error("Failed to write log to CSV: %s", e)


def fetch_logs(limit=200):
    """Fetch most recent logs from the database."""
    return execute_query(
        LOGS_DB,
        "SELECT * FROM system_logs ORDER BY id DESC LIMIT ?",
        (limit,),
        fetch=True,
    )
