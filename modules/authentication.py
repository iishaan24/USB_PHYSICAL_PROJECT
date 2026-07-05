"""
authentication.py
Handles user authentication, password hashing (bcrypt), account lockout
tracking, and admin user-management operations.
"""

import bcrypt

from modules.database import USERS_DB, execute_query
from modules.logger import log_event


def hash_password(plain_password):
    """Hash a plaintext password using bcrypt and return the hash as str."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password, hashed_password):
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_user(username, plain_password, role="Employee"):
    """Create a new user account. Returns (success, message)."""
    existing = execute_query(
        USERS_DB, "SELECT id FROM users WHERE username = ?", (username,), fetchone=True
    )
    if existing:
        return False, "Username already exists."

    password_hash = hash_password(plain_password)
    execute_query(
        USERS_DB,
        "INSERT INTO users (username, password_hash, role, is_active) VALUES (?, ?, ?, 1)",
        (username, password_hash, role),
    )
    log_event("User Created", "User '%s' created with role '%s'" % (username, role))
    return True, "User created successfully."


def delete_user(username):
    execute_query(USERS_DB, "DELETE FROM users WHERE username = ?", (username,))
    log_event("User Deleted", "User '%s' deleted" % username)
    return True, "User deleted."


def set_user_active(username, active):
    execute_query(
        USERS_DB, "UPDATE users SET is_active = ? WHERE username = ?", (1 if active else 0, username)
    )
    log_event(
        "User " + ("Enabled" if active else "Disabled"),
        "User '%s' set to %s" % (username, "active" if active else "inactive"),
    )
    return True, "User updated."


def reset_password(username, new_password):
    password_hash = hash_password(new_password)
    execute_query(
        USERS_DB, "UPDATE users SET password_hash = ?, failed_attempts = 0 WHERE username = ?",
        (password_hash, username),
    )
    log_event("Password Reset", "Password reset for user '%s'" % username)
    return True, "Password reset successfully."


def change_password(username, old_password, new_password):
    user = execute_query(
        USERS_DB, "SELECT * FROM users WHERE username = ?", (username,), fetchone=True
    )
    if not user:
        return False, "User not found."
    if not verify_password(old_password, user["password_hash"]):
        return False, "Old password is incorrect."
    reset_password(username, new_password)
    return True, "Password changed successfully."


def list_users():
    return execute_query(USERS_DB, "SELECT * FROM users ORDER BY id", fetch=True)


def get_user(username):
    return execute_query(USERS_DB, "SELECT * FROM users WHERE username = ?", (username,), fetchone=True)


MAX_FAILED_ATTEMPTS = 3


def authenticate(username, plain_password):
    """
    Attempt to log a user in.
    Returns a dict: {success, message, role, failed_attempts, locked}
    """
    user = get_user(username)

    if not user:
        log_event("Login Failed", "Unknown username '%s'" % username, username=username)
        return {"success": False, "message": "Invalid username or password.", "failed_attempts": None, "locked": False}

    if not user["is_active"]:
        log_event("Login Failed", "Disabled account '%s' attempted login" % username, username=username)
        return {"success": False, "message": "Account is disabled. Contact administrator.", "failed_attempts": user["failed_attempts"], "locked": True}

    if verify_password(plain_password, user["password_hash"]):
        execute_query(
            USERS_DB,
            "UPDATE users SET failed_attempts = 0, last_login = datetime('now') WHERE username = ?",
            (username,),
        )
        log_event("Login Success", "User '%s' logged in" % username, username=username)
        return {"success": True, "message": "Login successful.", "role": user["role"], "failed_attempts": 0, "locked": False}

    # wrong password
    new_failed = user["failed_attempts"] + 1
    execute_query(
        USERS_DB, "UPDATE users SET failed_attempts = ? WHERE username = ?", (new_failed, username)
    )
    log_event("Wrong Password", "Failed login attempt #%d for '%s'" % (new_failed, username), username=username)

    locked = new_failed >= MAX_FAILED_ATTEMPTS
    if locked:
        execute_query(USERS_DB, "UPDATE users SET is_active = 0 WHERE username = ?", (username,))
        log_event("User Disabled", "Account '%s' locked after %d failed attempts" % (username, new_failed), username=username)

    return {
        "success": False,
        "message": "Invalid username or password.",
        "failed_attempts": new_failed,
        "locked": locked,
    }


def verify_admin_password(username, plain_password):
    """Used for re-confirming identity before sensitive actions (e.g. USB toggle)."""
    user = get_user(username)
    if not user:
        return False
    return verify_password(plain_password, user["password_hash"])


def bootstrap_default_admin():
    """Create a default admin account on first run if no users exist."""
    users = list_users()
    if not users:
        default_password = "Admin@123"
        create_user("admin", default_password, role="Admin")
        return default_password
    return None
