"""
smtp_mail.py
Gmail SMTP delivery with Fernet-encrypted App Password storage.
Supports plain text, HTML, and optional attachments for alerts and reports.
"""

import mimetypes
import os
import ssl
from datetime import datetime
import smtplib
from email.message import EmailMessage

from cryptography.fernet import Fernet, InvalidToken

from modules.database import USERS_DB, execute_query
from modules.logger import log_event


MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(MODULE_DIR)
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")
KEY_FILE = os.path.join(ASSETS_DIR, "key.key")
DEFAULT_SMTP_SERVER = "smtp.gmail.com"
DEFAULT_SMTP_PORT = 587
DEFAULT_TIMEOUT = 15


class SMTPMailer:
    """Encapsulates SMTP configuration, encryption, and delivery."""

    def __init__(self, db_path=USERS_DB, key_path=KEY_FILE, timeout=DEFAULT_TIMEOUT):
        self.db_path = db_path
        self.key_path = key_path
        self.timeout = timeout

    def _ensure_key(self):
        """Create the Fernet key file if it does not already exist."""
        if not os.path.exists(ASSETS_DIR):
            os.makedirs(ASSETS_DIR, exist_ok=True)

        if not os.path.exists(self.key_path):
            key = Fernet.generate_key()
            with open(self.key_path, "wb") as key_file:
                key_file.write(key)
            return key

        with open(self.key_path, "rb") as key_file:
            key = key_file.read().strip()

        if not key:
            key = Fernet.generate_key()
            with open(self.key_path, "wb") as key_file:
                key_file.write(key)
        return key

    def _fernet(self):
        return Fernet(self._ensure_key())

    @staticmethod
    def _default_settings():
        return {
            "id": None,
            "sender_email": "",
            "app_password": "",
            "receiver_email": "",
            "smtp_server": DEFAULT_SMTP_SERVER,
            "smtp_port": DEFAULT_SMTP_PORT,
            "updated_at": None,
        }

    @staticmethod
    def _is_valid_email(email_address):
        if not email_address:
            return False
        if "@" not in email_address:
            return False
        local_part, domain_part = email_address.rsplit("@", 1)
        return bool(local_part) and "." in domain_part and not domain_part.startswith(".")

    def encrypt_password(self, plain_password):
        """Encrypt the Gmail App Password before storage."""
        if plain_password is None or not str(plain_password).strip():
            return False, "App Password cannot be empty."

        try:
            token = self._fernet().encrypt(str(plain_password).encode("utf-8"))
            return True, token.decode("utf-8")
        except Exception as exc:
            return False, "Failed to encrypt App Password: %s" % exc

    def decrypt_password(self, encrypted_password):
        """Decrypt the stored App Password from SQLite."""
        if encrypted_password is None or not str(encrypted_password).strip():
            return False, "App Password is missing."

        try:
            token = str(encrypted_password).encode("utf-8")
            decrypted = self._fernet().decrypt(token)
            return True, decrypted.decode("utf-8")
        except InvalidToken:
            return False, "Stored App Password could not be decrypted. Save SMTP settings again to regenerate it."
        except Exception as exc:
            return False, "Failed to decrypt App Password: %s" % exc

    def load_settings(self):
        """Load the latest SMTP settings record from SQLite."""
        try:
            row = execute_query(self.db_path, "SELECT * FROM smtp_settings ORDER BY id DESC LIMIT 1", fetchone=True)
            settings = self._default_settings()
            if not row:
                return True, settings

            settings["id"] = row["id"]
            settings["sender_email"] = row["sender_email"] or ""
            settings["receiver_email"] = row["receiver_email"] or ""
            settings["smtp_server"] = row["smtp_server"] or DEFAULT_SMTP_SERVER
            settings["smtp_port"] = int(row["smtp_port"] or DEFAULT_SMTP_PORT)
            settings["updated_at"] = row["updated_at"]

            encrypted_password = row["app_password"] if "app_password" in row.keys() else None
            legacy_password = row["sender_password"] if "sender_password" in row.keys() else None

            if encrypted_password:
                ok, decrypted = self.decrypt_password(encrypted_password)
                if not ok:
                    return False, decrypted
                settings["app_password"] = decrypted
            elif legacy_password:
                settings["app_password"] = legacy_password

            return True, settings
        except Exception as exc:
            return False, "Failed to load SMTP settings: %s" % exc

    def save_settings(self, sender_email, app_password, receiver_email, smtp_server=DEFAULT_SMTP_SERVER, smtp_port=DEFAULT_SMTP_PORT):
        """Validate and save the single SMTP configuration row."""
        sender_email = (sender_email or "").strip()
        app_password = (app_password or "").strip()
        receiver_email = (receiver_email or "").strip()
        smtp_server = (smtp_server or DEFAULT_SMTP_SERVER).strip() or DEFAULT_SMTP_SERVER

        try:
            smtp_port = int(smtp_port)
        except (TypeError, ValueError):
            return False, "Port must be an integer."

        if not sender_email or not app_password or not receiver_email:
            return False, "Sender Email, App Password, and Receiver Email cannot be empty."

        if not self._is_valid_email(sender_email):
            return False, "Sender Email is not valid."

        if not self._is_valid_email(receiver_email):
            return False, "Receiver Email is not valid."

        encrypted_ok, encrypted_password = self.encrypt_password(app_password)
        if not encrypted_ok:
            return False, encrypted_password

        try:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            execute_query(self.db_path, "DELETE FROM smtp_settings")
            execute_query(
                self.db_path,
                "INSERT INTO smtp_settings (sender_email, app_password, receiver_email, smtp_server, smtp_port, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (sender_email, encrypted_password, receiver_email, smtp_server, smtp_port, timestamp),
            )
            return True, "SMTP settings saved successfully."
        except Exception as exc:
            return False, "Failed to save SMTP settings: %s" % exc

    def _resolve_settings(self, settings=None):
        if settings is not None:
            resolved = self._default_settings()
            resolved.update(settings)
            return True, resolved
        return self.load_settings()

    def _build_message(self, subject, plain_body, html_body=None, attachments=None, settings=None):
        ok, settings_or_message = self._resolve_settings(settings)
        if not ok:
            return False, settings_or_message, None

        resolved = settings_or_message
        if not resolved.get("sender_email") or not resolved.get("app_password") or not resolved.get("receiver_email"):
            return False, "Missing settings. Configure SMTP first.", None

        if not self._is_valid_email(resolved.get("sender_email", "")):
            return False, "Wrong email. Sender email is not valid.", None

        if not self._is_valid_email(resolved.get("receiver_email", "")):
            return False, "Wrong email. Receiver email is not valid.", None

        ok_password, password_or_message = self.decrypt_password(resolved.get("app_password"))
        if ok_password:
            app_password = password_or_message
        else:
            # Backward compatibility for already-plain values if a legacy database exists.
            app_password = resolved.get("app_password", "")
            if not app_password:
                return False, password_or_message, None

        message = EmailMessage()
        message["From"] = resolved["sender_email"]
        message["To"] = resolved["receiver_email"]
        message["Subject"] = subject
        message.set_content(plain_body or "")
        if html_body:
            message.add_alternative(html_body, subtype="html")

        for attachment_path in attachments or []:
            if not attachment_path or not os.path.exists(attachment_path):
                continue

            mime_type, _ = mimetypes.guess_type(attachment_path)
            if mime_type:
                maintype, subtype = mime_type.split("/", 1)
            else:
                maintype, subtype = "application", "octet-stream"

            with open(attachment_path, "rb") as attachment_file:
                message.add_attachment(
                    attachment_file.read(),
                    maintype=maintype,
                    subtype=subtype,
                    filename=os.path.basename(attachment_path),
                )

        return True, (resolved, app_password), message

    def _send_message(self, subject, plain_body, html_body=None, attachments=None, settings=None):
        ok, payload, message = self._build_message(subject, plain_body, html_body=html_body, attachments=attachments, settings=settings)
        if not ok:
            return False, payload

        resolved_settings, app_password = payload
        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(resolved_settings["smtp_server"], resolved_settings["smtp_port"], timeout=self.timeout) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(resolved_settings["sender_email"], app_password)
                server.send_message(message)

            log_event("Email Sent", "Subject: %s" % subject)
            return True, "Success"
        except smtplib.SMTPAuthenticationError:
            return False, "Authentication failed. Check the Gmail App Password and sender email."
        except smtplib.SMTPRecipientsRefused:
            return False, "Wrong email. The receiver address was refused by the SMTP server."
        except smtplib.SMTPSenderRefused:
            return False, "Wrong email. The sender address was refused by the SMTP server."
        except smtplib.SMTPNotSupportedError:
            return False, "TLS failure. The SMTP server does not support STARTTLS."
        except smtplib.SMTPConnectError:
            return False, "No internet or SMTP connection failed."
        except TimeoutError:
            return False, "SMTP timeout while connecting to Gmail."
        except ssl.SSLError:
            return False, "TLS failure while securing the SMTP connection."
        except OSError as exc:
            return False, "No internet or network error: %s" % exc
        except Exception as exc:
            return False, "Failed to send email: %s" % exc

    def send_test_email(self, settings=None):
        subject = "USB SecureShield Test Email"
        plain_body = "This confirms that Gmail SMTP has been configured successfully."
        html_body = "<p>This confirms that Gmail SMTP has been configured successfully.</p>"
        return self._send_message(subject, plain_body, html_body=html_body, settings=settings)

    def send_usb_enabled_email(self, username, settings=None):
        subject = "USB SecureShield Alert: USB Enabled"
        plain_body = "USB mass storage was enabled by user '%s'." % username
        html_body = "<p>USB mass storage was enabled by user <strong>%s</strong>.</p>" % username
        return self._send_message(subject, plain_body, html_body=html_body, settings=settings)

    def send_usb_disabled_email(self, username, settings=None):
        subject = "USB SecureShield Alert: USB Disabled"
        plain_body = "USB mass storage was disabled by user '%s'." % username
        html_body = "<p>USB mass storage was disabled by user <strong>%s</strong>.</p>" % username
        return self._send_message(subject, plain_body, html_body=html_body, settings=settings)

    def send_unknown_usb_email(self, device_name, vid, pid, serial, settings=None):
        subject = "USB SecureShield Alert: Unknown USB Device Detected"
        plain_body = (
            "An untrusted USB device was connected.\n\n"
            "Device: %s\nVID: %s\nPID: %s\nSerial: %s"
        ) % (device_name, vid, pid, serial)
        html_body = (
            "<p>An untrusted USB device was connected.</p>"
            "<ul>"
            "<li><strong>Device:</strong> %s</li>"
            "<li><strong>VID:</strong> %s</li>"
            "<li><strong>PID:</strong> %s</li>"
            "<li><strong>Serial:</strong> %s</li>"
            "</ul>"
        ) % (device_name, vid, pid, serial)
        return self._send_message(subject, plain_body, html_body=html_body, settings=settings)

    def send_wrong_password_email(self, username, attempt_count, snapshot_path=None, settings=None):
        subject = "USB SecureShield Alert: Wrong Password Attempt"
        plain_body = (
            "A failed login attempt was detected.\n\n"
            "Username: %s\n"
            "Failed Attempt #: %s"
        ) % (username, attempt_count)
        html_body = (
            "<p>A failed login attempt was detected.</p>"
            "<ul>"
            "<li><strong>Username:</strong> %s</li>"
            "<li><strong>Failed Attempt #:</strong> %s</li>"
            "</ul>"
        ) % (username, attempt_count)
        attachments = [snapshot_path] if snapshot_path else None
        return self._send_message(subject, plain_body, html_body=html_body, attachments=attachments, settings=settings)

    def send_daily_report(self, report_path, settings=None):
        subject = "USB SecureShield Daily Report"
        plain_body = "Please find attached the daily USB security report."
        html_body = "<p>Please find attached the daily USB security report.</p>"
        attachments = [report_path] if report_path else None
        return self._send_message(subject, plain_body, html_body=html_body, attachments=attachments, settings=settings)

    def send_report_attachment(self, subject, plain_body, html_body=None, attachments=None, settings=None):
        """Send a report or ad-hoc message with optional attachments."""
        return self._send_message(subject, plain_body, html_body=html_body, attachments=attachments, settings=settings)


_DEFAULT_MAILER = SMTPMailer()


def load_settings():
    return _DEFAULT_MAILER.load_settings()


def get_smtp_settings():
    success, result = load_settings()
    return result if success else None


def save_settings(sender_email, app_password, receiver_email, smtp_server=DEFAULT_SMTP_SERVER, smtp_port=DEFAULT_SMTP_PORT):
    return _DEFAULT_MAILER.save_settings(sender_email, app_password, receiver_email, smtp_server, smtp_port)


def save_smtp_settings(smtp_server, smtp_port, sender_email, sender_password, receiver_email, use_tls=True):
    """Backward-compatible wrapper for the existing settings UI."""
    return save_settings(sender_email, sender_password, receiver_email, smtp_server, smtp_port)


def encrypt_password(plain_password):
    return _DEFAULT_MAILER.encrypt_password(plain_password)


def decrypt_password(encrypted_password):
    return _DEFAULT_MAILER.decrypt_password(encrypted_password)


def send_test_email(settings=None):
    return _DEFAULT_MAILER.send_test_email(settings=settings)


def send_usb_enabled_email(username, settings=None):
    return _DEFAULT_MAILER.send_usb_enabled_email(username, settings=settings)


def send_usb_disabled_email(username, settings=None):
    return _DEFAULT_MAILER.send_usb_disabled_email(username, settings=settings)


def send_unknown_usb_email(device_name, vid, pid, serial, settings=None):
    return _DEFAULT_MAILER.send_unknown_usb_email(device_name, vid, pid, serial, settings=settings)


def send_wrong_password_email(username, attempt_count, snapshot_path=None, settings=None):
    return _DEFAULT_MAILER.send_wrong_password_email(username, attempt_count, snapshot_path=snapshot_path, settings=settings)


def send_daily_report(report_path, settings=None):
    return _DEFAULT_MAILER.send_daily_report(report_path, settings=settings)


def send_report_attachment(subject, plain_body, html_body=None, attachments=None, settings=None):
    return _DEFAULT_MAILER.send_report_attachment(subject, plain_body, html_body=html_body, attachments=attachments, settings=settings)


def alert_wrong_password(username, attempt_count, snapshot_path=None):
    return send_wrong_password_email(username, attempt_count, snapshot_path=snapshot_path)


def alert_usb_toggled(enabled, username):
    if enabled:
        return send_usb_enabled_email(username)
    return send_usb_disabled_email(username)


def alert_unknown_usb(device_name, vid, pid, serial):
    return send_unknown_usb_email(device_name, vid, pid, serial)
