"""
whitelist.py
Whitelist management page: view, add, and remove trusted USB devices.
"""

import tkinter as tk
from tkinter import messagebox

from modules import whitelist_manager
from gui import styles


class WhitelistPage(tk.Frame):
    def __init__(self, master, username):
        super().__init__(master, bg=styles.BG_DARK)
        self.username = username
        self._build_ui()

    def _build_ui(self):
        wrapper = tk.Frame(self, bg=styles.BG_DARK, padx=30, pady=24)
        wrapper.pack(fill="both", expand=True)

        tk.Label(wrapper, text="USB Whitelist", font=styles.FONT_TITLE,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w")
        tk.Label(wrapper, text="Manage trusted USB devices allowed on this system",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_DARK, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=(0, 20))

        form = tk.Frame(wrapper, bg=styles.BG_PANEL, padx=20, pady=16)
        form.pack(fill="x", pady=(0, 20))

        fields = ["Vendor ID (VID)", "Product ID (PID)", "Serial Number", "Device Name", "Owner"]
        self.entries = {}
        for i, field in enumerate(fields):
            tk.Label(form, text=field, bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY,
                     font=styles.FONT_BODY).grid(row=0, column=i, sticky="w", padx=6)
            entry = tk.Entry(form, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY, relief="flat", width=16)
            entry.grid(row=1, column=i, padx=6, ipady=5)
            self.entries[field] = entry

        add_btn = tk.Button(form, text="Add to Whitelist", command=self._add_device)
        styles.style_button(add_btn, bg=styles.ACCENT_GREEN, fg="#FFFFFF")
        add_btn.grid(row=1, column=len(fields), padx=(16, 0))

        tk.Label(wrapper, text="Trusted Devices", font=styles.FONT_HEADING,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w", pady=(10, 8))

        self.list_frame = tk.Frame(wrapper, bg=styles.BG_PANEL)
        self.list_frame.pack(fill="both", expand=True)

        self._refresh_list()

    def _add_device(self):
        vid = self.entries["Vendor ID (VID)"].get().strip()
        pid = self.entries["Product ID (PID)"].get().strip()
        serial = self.entries["Serial Number"].get().strip()
        name = self.entries["Device Name"].get().strip()
        owner = self.entries["Owner"].get().strip()

        if not vid or not pid:
            messagebox.showwarning("Missing Fields", "VID and PID are required.", parent=self)
            return

        success, message = whitelist_manager.add_trusted_device(vid, pid, serial, name, owner)
        if success:
            for entry in self.entries.values():
                entry.delete(0, "end")
            self._refresh_list()
        messagebox.showinfo("Whitelist", message, parent=self)

    def _remove_device(self, entry_id):
        if messagebox.askyesno("Confirm", "Remove this device from the whitelist?", parent=self):
            whitelist_manager.remove_trusted_device(entry_id)
            self._refresh_list()

    def _refresh_list(self):
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        devices = whitelist_manager.list_trusted_devices()

        if not devices:
            tk.Label(self.list_frame, text="No trusted devices added yet.",
                     bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY, font=styles.FONT_BODY, pady=16).pack()
            return

        header = tk.Frame(self.list_frame, bg=styles.BG_CARD, padx=12, pady=8)
        header.pack(fill="x")
        for text, width in [("Device", 24), ("VID", 8), ("PID", 8), ("Serial", 16), ("Owner", 16), ("Added", 18)]:
            tk.Label(header, text=text, width=width, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_CARD, fg=styles.TEXT_SECONDARY).pack(side="left")
        tk.Label(header, text="", width=10, bg=styles.BG_CARD).pack(side="left")

        for d in devices:
            row = tk.Frame(self.list_frame, bg=styles.BG_PANEL, padx=12, pady=6)
            row.pack(fill="x")
            for value, width in [
                (d["device_name"] or "-", 24), (d["vendor_id"], 8), (d["product_id"], 8),
                (d["serial_number"] or "-", 16), (d["owner"] or "-", 16), (d["added_on"], 18),
            ]:
                tk.Label(row, text=value, width=width, anchor="w", font=styles.FONT_BODY,
                         bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(side="left")

            remove_btn = tk.Button(row, text="Remove", command=lambda i=d["id"]: self._remove_device(i))
            styles.style_button(remove_btn, bg=styles.ACCENT_RED, fg="#FFFFFF")
            remove_btn.configure(padx=8, pady=2, font=("Segoe UI", 8, "bold"))
            remove_btn.pack(side="left", padx=6)
