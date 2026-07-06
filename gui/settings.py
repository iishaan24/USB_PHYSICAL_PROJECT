"""
settings.py
Settings page: SMTP configuration, snapshot folder, theme, startup,
auto-backup, plus (Admin only) User Management panel.
"""

import re
import tkinter as tk
from tkinter import messagebox, filedialog

from modules import smtp_mail, authentication, password_generator
from gui import styles


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class SettingsPage(tk.Frame):
    def __init__(self, master, role):
        super().__init__(master, bg=styles.BG_DARK)
        self.role = role
        self._build_ui()

    def _build_ui(self):
        wrapper = tk.Frame(self, bg=styles.BG_DARK, padx=30, pady=24)
        wrapper.pack(fill="both", expand=True)

        tk.Label(wrapper, text="Settings", font=styles.FONT_TITLE,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w")
        tk.Label(wrapper, text="Configure SMTP, snapshots, and application preferences",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_DARK, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=(0, 20))

        self._build_smtp_section(wrapper)

        if self.role == "Admin":
            self._build_user_management_section(wrapper)

    # ---------------- SMTP ----------------

    def _build_smtp_section(self, parent):
        section = tk.Frame(parent, bg=styles.BG_PANEL, padx=20, pady=16)
        section.pack(fill="x", pady=(0, 20))

        tk.Label(section, text="SMTP SETTINGS", font=styles.FONT_HEADING,
                 bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        fields = [
            ("Sender Email", "sender_email"),
            ("App Password", "app_password"),
            ("Receiver Email", "receiver_email"),
            ("SMTP Server", "smtp_server"),
            ("Port", "smtp_port"),
        ]
        self.smtp_entries = {}

        self.smtp_status_label = tk.Label(
            section,
            text="",
            bg=styles.BG_PANEL,
            fg=styles.ACCENT_GREEN,
            font=styles.FONT_BODY,
            wraplength=640,
            justify="left",
        )
        self.smtp_status_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))

        for i, (label, key) in enumerate(fields, start=2):
            tk.Label(section, text=label, bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY,
                     font=styles.FONT_BODY).grid(row=i, column=0, sticky="w", pady=4)
            show = "*" if key == "app_password" else ""
            entry = tk.Entry(section, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat", width=36, show=show)
            entry.grid(row=i, column=1, sticky="w", padx=10, ipady=5)
            self.smtp_entries[key] = entry

        button_row = len(fields) + 2

        save_btn = tk.Button(section, text="Save Settings", command=self._save_smtp)
        styles.style_button(save_btn, bg=styles.ACCENT)
        save_btn.grid(row=button_row, column=0, sticky="w", pady=(12, 0))

        load_btn = tk.Button(section, text="Load Settings", command=self._load_smtp)
        styles.style_button(load_btn, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY)
        load_btn.grid(row=button_row, column=1, sticky="w", pady=(12, 0), padx=(10, 0))

        test_btn = tk.Button(section, text="Test Email", command=self._test_smtp)
        styles.style_button(test_btn, bg=styles.ACCENT_GREEN, fg="#FFFFFF")
        test_btn.grid(row=button_row + 1, column=0, columnspan=2, sticky="w", pady=(10, 0))

        self._load_smtp(silent=True)

    def _save_smtp(self):
        success, values = self._collect_smtp_values()
        if not success:
            messagebox.showerror("SMTP Settings", values, parent=self)
            return

        success, message = smtp_mail.save_smtp_settings(
            values["smtp_server"],
            values["smtp_port"],
            values["sender_email"],
            values["app_password"],
            values["receiver_email"],
        )
        self.smtp_status_label.configure(text=message, fg=styles.ACCENT_GREEN if success else styles.ACCENT_RED)
        if success:
            messagebox.showinfo("SMTP Settings", message, parent=self)
        else:
            messagebox.showerror("SMTP Settings", message, parent=self)

    def _load_smtp(self, silent=False):
        success, data = smtp_mail.load_settings()
        if not success:
            self.smtp_status_label.configure(text=data, fg=styles.ACCENT_RED)
            if not silent:
                messagebox.showerror("SMTP Settings", data, parent=self)
            return

        self.smtp_entries["sender_email"].delete(0, "end")
        self.smtp_entries["sender_email"].insert(0, data.get("sender_email", ""))
        self.smtp_entries["app_password"].delete(0, "end")
        self.smtp_entries["app_password"].insert(0, data.get("app_password", ""))
        self.smtp_entries["receiver_email"].delete(0, "end")
        self.smtp_entries["receiver_email"].insert(0, data.get("receiver_email", ""))
        self.smtp_entries["smtp_server"].delete(0, "end")
        self.smtp_entries["smtp_server"].insert(0, data.get("smtp_server", "smtp.gmail.com"))
        self.smtp_entries["smtp_port"].delete(0, "end")
        self.smtp_entries["smtp_port"].insert(0, str(data.get("smtp_port", 587)))
        self.smtp_status_label.configure(text="SMTP settings loaded.", fg=styles.ACCENT_GREEN)

    def _test_smtp(self):
        success, values = self._collect_smtp_values()
        if not success:
            messagebox.showerror("SMTP Settings", values, parent=self)
            return

        mailer = smtp_mail.SMTPMailer()
        success, message = mailer.send_test_email(settings=values)
        self.smtp_status_label.configure(text=message, fg=styles.ACCENT_GREEN if success else styles.ACCENT_RED)
        if success:
            messagebox.showinfo("SMTP Settings", message, parent=self)
        else:
            messagebox.showerror("SMTP Settings", message, parent=self)

    def _collect_smtp_values(self):
        sender_email = self.smtp_entries["sender_email"].get().strip()
        app_password = self.smtp_entries["app_password"].get().strip()
        receiver_email = self.smtp_entries["receiver_email"].get().strip()
        smtp_server = self.smtp_entries["smtp_server"].get().strip() or "smtp.gmail.com"
        smtp_port_text = self.smtp_entries["smtp_port"].get().strip() or "587"

        if not sender_email or not app_password or not receiver_email:
            return False, "Sender Email, App Password, and Receiver Email cannot be empty."

        if not self._is_valid_email(sender_email):
            return False, "Sender Email is not valid."

        if not self._is_valid_email(receiver_email):
            return False, "Receiver Email is not valid."

        try:
            smtp_port = int(smtp_port_text)
        except ValueError:
            return False, "Port must be an integer."

        if smtp_port <= 0 or smtp_port > 65535:
            return False, "Port must be between 1 and 65535."

        return True, {
            "sender_email": sender_email,
            "app_password": app_password,
            "receiver_email": receiver_email,
            "smtp_server": smtp_server,
            "smtp_port": smtp_port,
        }

    @staticmethod
    def _is_valid_email(email_address):
        return bool(EMAIL_PATTERN.fullmatch(email_address))

    # ---------------- User management (Admin only) ----------------

    def _build_user_management_section(self, parent):
        section = tk.Frame(parent, bg=styles.BG_PANEL, padx=20, pady=16)
        section.pack(fill="both", expand=True)

        tk.Label(section, text="User Management", font=styles.FONT_HEADING,
                 bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(anchor="w", pady=(0, 12))

        form = tk.Frame(section, bg=styles.BG_PANEL)
        form.pack(fill="x", pady=(0, 12))

        tk.Label(form, text="Username", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY,
                 font=styles.FONT_BODY).grid(row=0, column=0, sticky="w")
        self.new_username_entry = tk.Entry(form, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat", width=18)
        self.new_username_entry.grid(row=1, column=0, padx=(0, 8), ipady=5)

        tk.Label(form, text="Password", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY,
                 font=styles.FONT_BODY).grid(row=0, column=1, sticky="w")
        self.new_password_entry = tk.Entry(form, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat", width=18)
        self.new_password_entry.grid(row=1, column=1, padx=(0, 8), ipady=5)

        gen_btn = tk.Button(form, text="Generate", command=self._generate_password)
        styles.style_button(gen_btn, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY)
        gen_btn.grid(row=1, column=2, padx=(0, 8))

        tk.Label(form, text="Role", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY,
                 font=styles.FONT_BODY).grid(row=0, column=3, sticky="w")
        self.role_var = tk.StringVar(value="Employee")
        role_menu = tk.OptionMenu(form, self.role_var, "Employee", "Admin")
        role_menu.configure(bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat", highlightthickness=0)
        role_menu.grid(row=1, column=3, padx=(0, 8))

        create_btn = tk.Button(form, text="Create User", command=self._create_user)
        styles.style_button(create_btn, bg=styles.ACCENT_GREEN, fg="#FFFFFF")
        create_btn.grid(row=1, column=4)

        self.users_list_frame = tk.Frame(section, bg=styles.BG_PANEL)
        self.users_list_frame.pack(fill="both", expand=True, pady=(12, 0))

        self._refresh_users()

    def _generate_password(self):
        pw = password_generator.generate_password(length=16)
        self.new_password_entry.delete(0, "end")
        self.new_password_entry.insert(0, pw)

    def _create_user(self):
        username = self.new_username_entry.get().strip()
        password = self.new_password_entry.get()
        role = self.role_var.get()

        if not username or not password:
            messagebox.showwarning("Missing Fields", "Username and password are required.", parent=self)
            return

        success, message = authentication.create_user(username, password, role)
        messagebox.showinfo("User Management", message, parent=self)
        if success:
            self.new_username_entry.delete(0, "end")
            self.new_password_entry.delete(0, "end")
            self._refresh_users()

    def _refresh_users(self):
        for widget in self.users_list_frame.winfo_children():
            widget.destroy()

        users = authentication.list_users()

        header = tk.Frame(self.users_list_frame, bg=styles.BG_CARD, padx=10, pady=6)
        header.pack(fill="x")
        for text, width in [("Username", 18), ("Role", 10), ("Active", 8), ("Failed", 8)]:
            tk.Label(header, text=text, width=width, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_CARD, fg=styles.TEXT_SECONDARY).pack(side="left")

        for u in users:
            row = tk.Frame(self.users_list_frame, bg=styles.BG_PANEL, padx=10, pady=4)
            row.pack(fill="x")
            tk.Label(row, text=u["username"], width=18, anchor="w", bg=styles.BG_PANEL,
                     fg=styles.TEXT_PRIMARY, font=styles.FONT_BODY).pack(side="left")
            tk.Label(row, text=u["role"], width=10, anchor="w", bg=styles.BG_PANEL,
                     fg=styles.TEXT_PRIMARY, font=styles.FONT_BODY).pack(side="left")
            tk.Label(row, text="Yes" if u["is_active"] else "No", width=8, anchor="w", bg=styles.BG_PANEL,
                     fg=styles.ACCENT_GREEN if u["is_active"] else styles.ACCENT_RED,
                     font=styles.FONT_BODY).pack(side="left")
            tk.Label(row, text=str(u["failed_attempts"]), width=8, anchor="w", bg=styles.BG_PANEL,
                     fg=styles.TEXT_PRIMARY, font=styles.FONT_BODY).pack(side="left")

            toggle_text = "Disable" if u["is_active"] else "Enable"
            toggle_btn = tk.Button(row, text=toggle_text,
                                    command=lambda name=u["username"], active=u["is_active"]: self._toggle_user(name, active))
            styles.style_button(toggle_btn, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY)
            toggle_btn.configure(padx=8, pady=2, font=("Segoe UI", 8, "bold"))
            toggle_btn.pack(side="left", padx=4)

            reset_btn = tk.Button(row, text="Reset PW", command=lambda name=u["username"]: self._reset_password(name))
            styles.style_button(reset_btn, bg=styles.ACCENT_YELLOW, fg="#1F2937")
            reset_btn.configure(padx=8, pady=2, font=("Segoe UI", 8, "bold"))
            reset_btn.pack(side="left", padx=4)

            delete_btn = tk.Button(row, text="Delete", command=lambda name=u["username"]: self._delete_user(name))
            styles.style_button(delete_btn, bg=styles.ACCENT_RED, fg="#FFFFFF")
            delete_btn.configure(padx=8, pady=2, font=("Segoe UI", 8, "bold"))
            delete_btn.pack(side="left", padx=4)

    def _toggle_user(self, username, currently_active):
        authentication.set_user_active(username, not currently_active)
        self._refresh_users()

    def _reset_password(self, username):
        new_pw = password_generator.generate_password(length=16)
        authentication.reset_password(username, new_pw)
        messagebox.showinfo("Password Reset", "New password for %s:\n\n%s" % (username, new_pw), parent=self)

    def _delete_user(self, username):
        if messagebox.askyesno("Confirm Delete", "Delete user '%s'?" % username, parent=self):
            authentication.delete_user(username)
            self._refresh_users()
