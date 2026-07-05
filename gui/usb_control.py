"""
usb_control.py
USB Control page: Enable/Disable/Check Status/Refresh, protected by
password re-confirmation before any state change.
"""

import tkinter as tk
from tkinter import messagebox, simpledialog

from modules import usb_manager, authentication, smtp_mail
from gui import styles


class USBControlPage(tk.Frame):
    def __init__(self, master, username, role):
        super().__init__(master, bg=styles.BG_DARK)
        self.username = username
        self.role = role
        self._build_ui()

    def _build_ui(self):
        wrapper = tk.Frame(self, bg=styles.BG_DARK, padx=30, pady=24)
        wrapper.pack(fill="both", expand=True)

        tk.Label(wrapper, text="USB Control", font=styles.FONT_TITLE,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w")
        tk.Label(wrapper, text="Enable or disable USB mass storage system-wide",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_DARK, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=(0, 20))

        if not usb_manager.is_admin():
            warn = tk.Label(wrapper, text="⚠ Not running as Administrator. USB control actions will fail.",
                             font=styles.FONT_BODY, bg=styles.ACCENT_YELLOW, fg="#1F2937", padx=12, pady=8)
            warn.pack(fill="x", pady=(0, 16))

        status_card = tk.Frame(wrapper, bg=styles.BG_PANEL, padx=20, pady=20)
        status_card.pack(fill="x", pady=(0, 20))

        tk.Label(status_card, text="Current USB Status", font=styles.FONT_BODY,
                 bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(anchor="w")
        self.status_label = tk.Label(status_card, text="Checking...", font=("Segoe UI", 20, "bold"),
                                      bg=styles.BG_PANEL, fg=styles.ACCENT)
        self.status_label.pack(anchor="w", pady=(4, 0))

        btn_frame = tk.Frame(wrapper, bg=styles.BG_DARK)
        btn_frame.pack(fill="x", pady=10)

        enable_btn = tk.Button(btn_frame, text="Enable USB", command=self._enable_usb)
        styles.style_button(enable_btn, bg=styles.ACCENT_GREEN, fg="#FFFFFF")
        enable_btn.pack(side="left", padx=(0, 10))

        disable_btn = tk.Button(btn_frame, text="Disable USB", command=self._disable_usb)
        styles.style_button(disable_btn, bg=styles.ACCENT_RED, fg="#FFFFFF")
        disable_btn.pack(side="left", padx=(0, 10))

        check_btn = tk.Button(btn_frame, text="Check Status", command=self._refresh_status)
        styles.style_button(check_btn, bg=styles.ACCENT)
        check_btn.pack(side="left", padx=(0, 10))

        refresh_btn = tk.Button(btn_frame, text="Refresh Devices", command=self._refresh_devices)
        styles.style_button(refresh_btn, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY)
        refresh_btn.pack(side="left")

        tk.Label(wrapper, text="Connected USB Storage Devices", font=styles.FONT_HEADING,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w", pady=(20, 8))

        self.devices_frame = tk.Frame(wrapper, bg=styles.BG_PANEL)
        self.devices_frame.pack(fill="both", expand=True)

        self._refresh_status()
        self._refresh_devices()

    def _confirm_password(self):
        pw = simpledialog.askstring("Confirm Identity", "Re-enter your password to continue:", show="*", parent=self)
        if pw is None:
            return False
        if not authentication.verify_admin_password(self.username, pw):
            messagebox.showerror("Access Denied", "Incorrect password.", parent=self)
            return False
        return True

    def _enable_usb(self):
        if not self._confirm_password():
            return
        success, message = usb_manager.enable_usb(username=self.username)
        if success:
            messagebox.showinfo("USB Control", message, parent=self)
            try:
                smtp_mail.alert_usb_toggled(True, self.username)
            except Exception:
                pass
        else:
            messagebox.showerror("USB Control", message, parent=self)
        self._refresh_status()

    def _disable_usb(self):
        if not self._confirm_password():
            return
        success, message = usb_manager.disable_usb(username=self.username)
        if success:
            messagebox.showinfo("USB Control", message, parent=self)
            try:
                smtp_mail.alert_usb_toggled(False, self.username)
            except Exception:
                pass
        else:
            messagebox.showerror("USB Control", message, parent=self)
        self._refresh_status()

    def _refresh_status(self):
        status = usb_manager.check_status()
        self.status_label.configure(text=status)
        if status == "ENABLED":
            self.status_label.configure(fg=styles.ACCENT_GREEN)
        elif status == "DISABLED":
            self.status_label.configure(fg=styles.ACCENT_RED)
        else:
            self.status_label.configure(fg=styles.ACCENT_YELLOW)

    def _refresh_devices(self):
        for widget in self.devices_frame.winfo_children():
            widget.destroy()

        devices = usb_manager.list_connected_usb_devices()

        if not devices:
            tk.Label(self.devices_frame, text="No USB storage devices detected.",
                     bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY, font=styles.FONT_BODY, pady=16).pack()
            return

        header = tk.Frame(self.devices_frame, bg=styles.BG_CARD, padx=12, pady=8)
        header.pack(fill="x")
        for text, width in [("Device", 40), ("VID", 10), ("PID", 10), ("Serial", 20)]:
            tk.Label(header, text=text, width=width, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_CARD, fg=styles.TEXT_SECONDARY).pack(side="left")

        for d in devices:
            vid, pid = usb_manager.parse_vid_pid(d.get("pnp_device_id", ""))
            row = tk.Frame(self.devices_frame, bg=styles.BG_PANEL, padx=12, pady=8)
            row.pack(fill="x")
            tk.Label(row, text=d["name"], width=40, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(side="left")
            tk.Label(row, text=vid or "-", width=10, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(side="left")
            tk.Label(row, text=pid or "-", width=10, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(side="left")
            tk.Label(row, text=d.get("serial") or "-", width=20, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(side="left")
