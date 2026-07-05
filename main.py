"""
main.py
USB SecureShield - Intelligent USB Physical Security & Monitoring System
Entry point: initializes the database, checks admin privileges, and
launches the login window followed by the main dashboard.

Run with: python main.py   (as Administrator, on Windows)
"""

import sys
import tkinter as tk
from tkinter import messagebox

from modules.database import init_databases
from modules.authentication import bootstrap_default_admin
from modules.usb_manager import is_admin
from gui.login import LoginWindow
from gui.dashboard import DashboardWindow
from gui import styles

APP_TITLE = "USB SecureShield"
APP_MIN_WIDTH = 1000
APP_MIN_HEIGHT = 650


class SecureShieldApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP_TITLE)
        self.root.geometry("%dx%d" % (APP_MIN_WIDTH, APP_MIN_HEIGHT))
        self.root.minsize(APP_MIN_WIDTH, APP_MIN_HEIGHT)
        self.root.configure(bg=styles.BG_DARK)

        self.current_view = None
        self._show_login()

    def _clear_view(self):
        if self.current_view is not None:
            self.current_view.destroy()
            self.current_view = None

    def _show_login(self):
        self._clear_view()
        self.current_view = LoginWindow(self.root, on_login_success=self._on_login_success)
        self.current_view.pack(fill="both", expand=True)

    def _on_login_success(self, username, role):
        self._clear_view()
        self.current_view = DashboardWindow(self.root, username, role, on_logout=self._show_login)
        self.current_view.pack(fill="both", expand=True)

    def run(self):
        self.root.mainloop()


def main():
    # Initialize database schema
    init_databases()

    # Create a default admin account on first run
    default_password = bootstrap_default_admin()

    # Check for administrator privileges (required for registry USB control)
    if sys.platform == "win32" and not is_admin():
        temp_root = tk.Tk()
        temp_root.withdraw()
        messagebox.showwarning(
            APP_TITLE,
            "This application is not running as Administrator.\n\n"
            "USB Enable/Disable features require Administrator privileges.\n"
            "Please restart the application by right-clicking and selecting "
            "'Run as administrator'.",
        )
        temp_root.destroy()

    app = SecureShieldApp()

    if default_password:
        messagebox.showinfo(
            APP_TITLE,
            "A default administrator account has been created:\n\n"
            "Username: admin\n"
            "Password: %s\n\n"
            "Please log in and change this password immediately." % default_password,
        )

    app.run()


if __name__ == "__main__":
    main()
