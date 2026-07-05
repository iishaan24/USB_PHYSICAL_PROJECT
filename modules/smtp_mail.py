"""
smtp_mail.py
Sends email alerts (wrong password, USB enabled/disabled, unknown USB,
daily reports) via SMTP, with optional attachments (snapshots, logs,
reports). SMTP settings are read from the users.db smtp_settings table.
"""

import smtplib
import ssl
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

from modules.database import USERS_DB, execute_query
from modules.logger import log_event


def get_smtp_settings():
    row = execute_query(USERS_DB, "SELECT * FROM smtp_settings ORDER BY id DESC LIMIT 1", fetchone=True)
    return row


def save_smtp_settings(smtp_server, smtp_port, sender_email, sender_password, receiver_email, use_tls=True):
    existing = get_smtp_settings()
    if existing:
        execute_query(
            USERS_DB,
            "UPDATE smtp_settings SET smtp_server=?, smtp_port=?, sender_email=?, "
            "sender_password=?, receiver_email=?, use_tls=? WHERE id=?",
            (smtp_server, smtp_port, sender_email, sender_password, receiver_email, int(use_tls), existing["id"]),
        )
    else:
        execute_query(
            USERS_DB,
            "INSERT INTO smtp_settings (smtp_server, smtp_port, sender_email, sender_password, "
            "receiver_email, use_tls) VALUES (?, ?, ?, ?, ?, ?)",
            (smtp_server, smtp_port, sender_email, sender_password, receiver_email, int(use_tls)),
        )
    return True, "SMTP settings saved."


def send_email(subject, body, attachments=None):
    """
    Send an email using stored SMTP settings.
    attachments: list of file paths to attach.
    Returns (success, message).
    """
    settings = get_smtp_settings()
    if not settings:
        return False, "SMTP settings are not configured."

    try:
        msg = MIMEMultipart()
        msg["From"] = settings["sender_email"]
        msg["To"] = settings["receiver_email"]
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        for path in (attachments or []):
            if path and os.path.exists(path):
                with open(path, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    "attachment; filename=%s" % os.path.basename(path),
                )
                msg.attach(part)

        context = ssl.create_default_context()
        with smtplib.SMTP(settings["smtp_server"], settings["smtp_port"], timeout=15) as server:
            if settings["use_tls"]:
                server.starttls(context=context)
            server.login(settings["sender_email"], settings["sender_password"])
            server.sendmail(settings["sender_email"], settings["receiver_email"], msg.as_string())

        log_event("Email Sent", "Subject: %s" % subject)
        return True, "Email sent successfully."

    except Exception as e:
        log_event("Email Error", "Failed to send email '%s': %s" % (subject, e))
        return False, "Failed to send email: %s" % e


# ---- Convenience wrappers for specific alert types ----

def alert_wrong_password(username, attempt_count, snapshot_path=None):
    subject = "USB SecureShield Alert: Wrong Password Attempt"
    body = (
        "A failed login attempt was detected.\n\n"
        "Username: %s\n"
        "Failed Attempt #: %s\n"
    ) % (username, attempt_count)
    attachments = [snapshot_path] if snapshot_path else None
    return send_email(subject, body, attachments)


def alert_usb_toggled(enabled, username):
    subject = "USB SecureShield Alert: USB %s" % ("Enabled" if enabled else "Disabled")
    body = "USB mass storage was %s by user '%s'." % ("enabled" if enabled else "disabled", username)
    return send_email(subject, body)


def alert_unknown_usb(device_name, vid, pid, serial):
    subject = "USB SecureShield Alert: Unknown USB Device Detected"
    body = (
        "An untrusted USB device was connected.\n\n"
        "Device: %s\nVID: %s\nPID: %s\nSerial: %s\n"
    ) % (device_name, vid, pid, serial)
    return send_email(subject, body)


def send_daily_report(report_path):
    subject = "USB SecureShield: Daily Report"
    body = "Please find attached the daily USB security report."
    return send_email(subject, body, [report_path] if report_path else None)
