"""
login.py
Login window: authentication, change password, forgot password (admin
reset flow), and "remember me" (stores last username only, not password).
"""

import tkinter as tk
from tkinter import messagebox
import json
import os

from modules import authentication, snapshot, smtp_mail
from gui import styles

REMEMBER_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "remember_me.json"
)


class LoginWindow(tk.Frame):
    def __init__(self, master, on_login_success):
        super().__init__(master, bg=styles.BG_DARK)
        self.master = master
        self.on_login_success = on_login_success
        self.remember_var = tk.BooleanVar()
        self._build_ui()
        self._load_remembered_username()

    def _build_ui(self):
        container = tk.Frame(self, bg=styles.BG_PANEL, padx=40, pady=40)
        container.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(container, text="USB SecureShield", font=styles.FONT_TITLE,
                 bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(pady=(0, 4))
        tk.Label(container, text="Intelligent USB Physical Security & Monitoring",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(pady=(0, 24))

        tk.Label(container, text="Username", font=styles.FONT_BODY,
                 bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY, anchor="w").pack(fill="x")
        self.username_entry = tk.Entry(container, font=styles.FONT_BODY, bg=styles.BG_CARD,
                                        fg=styles.TEXT_PRIMARY, insertbackground=styles.TEXT_PRIMARY,
                                        relief="flat", width=32)
        self.username_entry.pack(pady=(4, 14), ipady=6)

        tk.Label(container, text="Password", font=styles.FONT_BODY,
                 bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY, anchor="w").pack(fill="x")
        self.password_entry = tk.Entry(container, font=styles.FONT_BODY, bg=styles.BG_CARD,
                                        fg=styles.TEXT_PRIMARY, insertbackground=styles.TEXT_PRIMARY,
                                        relief="flat", width=32, show="*")
        self.password_entry.pack(pady=(4, 10), ipady=6)
        self.password_entry.bind("<Return>", lambda e: self._attempt_login())

        remember_chk = tk.Checkbutton(
            container, text="Remember Me", variable=self.remember_var,
            bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY, selectcolor=styles.BG_CARD,
            activebackground=styles.BG_PANEL, font=styles.FONT_BODY,
        )
        remember_chk.pack(anchor="w", pady=(0, 16))

        login_btn = tk.Button(container, text="LOGIN", command=self._attempt_login)
        styles.style_button(login_btn, bg=styles.ACCENT)
        login_btn.pack(fill="x", pady=(0, 10))

        links_frame = tk.Frame(container, bg=styles.BG_PANEL)
        links_frame.pack(fill="x")

        change_pw_link = tk.Label(links_frame, text="Change Password", font=styles.FONT_BODY,
                                   bg=styles.BG_PANEL, fg=styles.ACCENT, cursor="hand2")
        change_pw_link.pack(side="left")
        change_pw_link.bind("<Button-1>", lambda e: self._open_change_password())

        forgot_link = tk.Label(links_frame, text="Forgot Password", font=styles.FONT_BODY,
                                bg=styles.BG_PANEL, fg=styles.ACCENT, cursor="hand2")
        forgot_link.pack(side="right")
        forgot_link.bind("<Button-1>", lambda e: self._open_forgot_password())

    def _load_remembered_username(self):
        if os.path.exists(REMEMBER_FILE):
            try:
                with open(REMEMBER_FILE, "r") as f:
                    data = json.load(f)
                self.username_entry.insert(0, data.get("username", ""))
                self.remember_var.set(True)
            except Exception:
                pass

    def _save_remembered_username(self, username):
        os.makedirs(os.path.dirname(REMEMBER_FILE), exist_ok=True)
        if self.remember_var.get():
            with open(REMEMBER_FILE, "w") as f:
                json.dump({"username": username}, f)
        elif os.path.exists(REMEMBER_FILE):
            os.remove(REMEMBER_FILE)

    def _attempt_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showwarning("Missing Fields", "Please enter both username and password.")
            return

        result = authentication.authenticate(username, password)

        if result["success"]:
            self._save_remembered_username(username)
            self.on_login_success(username, result["role"])
            return

        # Wrong password / intruder detection
        if result.get("failed_attempts"):
            snapshot_path = snapshot.capture_intruder_snapshot(username=username)
            try:
                smtp_mail.alert_wrong_password(username, result["failed_attempts"], snapshot_path)
            except Exception:
                pass

            from modules.database import LOGS_DB, execute_query
            import socket
            execute_query(
                LOGS_DB,
                "INSERT INTO intruder_attempts (username, computer_name, ip_address, failed_count, snapshot_path) "
                "VALUES (?, ?, ?, ?, ?)",
                (username, socket.gethostname(), self._get_local_ip(), result["failed_attempts"], snapshot_path),
            )

        if result.get("locked"):
            messagebox.showerror("Account Locked",
                                  "Too many failed attempts. Account has been disabled.\nContact your administrator.")
        else:
            messagebox.showerror("Login Failed", result["message"])

        self.password_entry.delete(0, "end")

    @staticmethod
    def _get_local_ip():
        import socket
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def _open_change_password(self):
        ChangePasswordDialog(self.master)

    def _open_forgot_password(self):
        messagebox.showinfo(
            "Forgot Password",
            "Please contact your system administrator to reset your password from the User Management panel.",
        )


class ChangePasswordDialog(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master, bg=styles.BG_PANEL)
        self.title("Change Password")
        self.geometry("360x320")
        self.resizable(False, False)
        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 20, "pady": 6}

        tk.Label(self, text="Change Password", font=styles.FONT_HEADING,
                 bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(pady=(20, 10))

        tk.Label(self, text="Username", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(anchor="w", **pad)
        self.username_entry = tk.Entry(self, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat")
        self.username_entry.pack(fill="x", padx=20, ipady=5)

        tk.Label(self, text="Old Password", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(anchor="w", **pad)
        self.old_pw_entry = tk.Entry(self, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat", show="*")
        self.old_pw_entry.pack(fill="x", padx=20, ipady=5)

        tk.Label(self, text="New Password", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(anchor="w", **pad)
        self.new_pw_entry = tk.Entry(self, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat", show="*")
        self.new_pw_entry.pack(fill="x", padx=20, ipady=5)

        submit_btn = tk.Button(self, text="Update Password", command=self._submit)
        styles.style_button(submit_btn)
        submit_btn.pack(pady=20, padx=20, fill="x")

    def _submit(self):
        username = self.username_entry.get().strip()
        old_pw = self.old_pw_entry.get()
        new_pw = self.new_pw_entry.get()

        if not username or not old_pw or not new_pw:
            messagebox.showwarning("Missing Fields", "All fields are required.", parent=self)
            return

        success, message = authentication.change_password(username, old_pw, new_pw)
        if success:
            messagebox.showinfo("Success", message, parent=self)
            self.destroy()
        else:
            messagebox.showerror("Error", message, parent=self)
