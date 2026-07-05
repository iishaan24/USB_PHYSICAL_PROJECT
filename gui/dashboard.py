"""
dashboard.py
Main application shell after login: sidebar navigation + dashboard
overview showing USB status, connected devices, alert counts, etc.
"""

import tkinter as tk
from datetime import datetime, timedelta

from modules import usb_manager, monitoring
from modules.database import LOGS_DB, execute_query
from modules.whitelist_manager import list_trusted_devices
from gui import styles
from gui.usb_control import USBControlPage
from gui.whitelist import WhitelistPage
from gui.reports import ReportsPage
from gui.settings import SettingsPage
from gui.about import AboutPage


class DashboardWindow(tk.Frame):
    def __init__(self, master, username, role, on_logout):
        super().__init__(master, bg=styles.BG_DARK)
        self.master = master
        self.username = username
        self.role = role
        self.on_logout = on_logout

        self.usb_monitor = monitoring.USBMonitor(poll_interval=4, on_event=self._on_usb_event)
        self.usb_monitor.start()

        self.pages = {}
        self.current_page_name = None

        self._build_layout()
        self.show_page("Dashboard")

    # ---------------- Layout ----------------

    def _build_layout(self):
        self.sidebar = tk.Frame(self, bg=styles.BG_PANEL, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.content_area = tk.Frame(self, bg=styles.BG_DARK)
        self.content_area.pack(side="right", fill="both", expand=True)

        self._build_sidebar()

    def _build_sidebar(self):
        tk.Label(self.sidebar, text="USB SecureShield", font=styles.FONT_HEADING,
                 bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY, wraplength=190, justify="left").pack(
            pady=(24, 4), padx=16, anchor="w")
        tk.Label(self.sidebar, text="%s (%s)" % (self.username, self.role), font=styles.FONT_BODY,
                 bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(pady=(0, 20), padx=16, anchor="w")

        nav_items = ["Dashboard", "USB Control", "Whitelist", "Reports", "Settings", "About"]
        self.nav_buttons = {}
        for item in nav_items:
            btn = tk.Button(self.sidebar, text=item, anchor="w",
                             command=lambda name=item: self.show_page(name))
            btn.configure(bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY, font=styles.FONT_BODY,
                          relief="flat", bd=0, padx=16, pady=10, cursor="hand2",
                          activebackground=styles.BG_CARD, activeforeground=styles.TEXT_PRIMARY)
            btn.pack(fill="x")
            self.nav_buttons[item] = btn

        logout_btn = tk.Button(self.sidebar, text="Logout", command=self._logout)
        styles.style_button(logout_btn, bg=styles.ACCENT_RED, fg="#FFFFFF")
        logout_btn.pack(side="bottom", fill="x", padx=16, pady=20)

    def _logout(self):
        self.usb_monitor.stop()
        self.on_logout()

    def _on_usb_event(self, event):
        # Refresh dashboard if it's currently visible
        if self.current_page_name == "Dashboard":
            self.after(0, self._refresh_dashboard_data)

    # ---------------- Page routing ----------------

    def show_page(self, name):
        for n, btn in self.nav_buttons.items():
            btn.configure(bg=styles.BG_CARD if n == name else styles.BG_PANEL,
                          fg=styles.TEXT_PRIMARY if n == name else styles.TEXT_SECONDARY)

        for widget in self.content_area.winfo_children():
            widget.destroy()

        self.current_page_name = name

        if name == "Dashboard":
            self._render_dashboard()
        elif name == "USB Control":
            USBControlPage(self.content_area, self.username, self.role).pack(fill="both", expand=True)
        elif name == "Whitelist":
            WhitelistPage(self.content_area, self.username).pack(fill="both", expand=True)
        elif name == "Reports":
            ReportsPage(self.content_area).pack(fill="both", expand=True)
        elif name == "Settings":
            SettingsPage(self.content_area, self.role).pack(fill="both", expand=True)
        elif name == "About":
            AboutPage(self.content_area).pack(fill="both", expand=True)

    # ---------------- Dashboard overview ----------------

    def _render_dashboard(self):
        wrapper = tk.Frame(self.content_area, bg=styles.BG_DARK, padx=30, pady=24)
        wrapper.pack(fill="both", expand=True)

        tk.Label(wrapper, text="Dashboard", font=styles.FONT_TITLE,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w")
        tk.Label(wrapper, text="Real-time overview of USB security status",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_DARK, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=(0, 20))

        self.cards_frame = tk.Frame(wrapper, bg=styles.BG_DARK)
        self.cards_frame.pack(fill="x")

        self.activity_frame = tk.Frame(wrapper, bg=styles.BG_DARK, pady=20)
        self.activity_frame.pack(fill="both", expand=True)

        self._refresh_dashboard_data()

    def _stat_card(self, parent, title, value, color):
        card = tk.Frame(parent, bg=styles.BG_PANEL, padx=18, pady=16)
        tk.Label(card, text=str(value), font=("Segoe UI", 22, "bold"), bg=styles.BG_PANEL, fg=color).pack(anchor="w")
        tk.Label(card, text=title, font=styles.FONT_BODY, bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(anchor="w")
        return card

    def _refresh_dashboard_data(self):
        for widget in self.cards_frame.winfo_children():
            widget.destroy()
        for widget in self.activity_frame.winfo_children():
            widget.destroy()

        usb_status = usb_manager.check_status()
        connected_devices = usb_manager.list_connected_usb_devices()
        trusted = list_trusted_devices()

        since_today = datetime.now().strftime("%Y-%m-%d 00:00:00")
        today_alerts = execute_query(
            LOGS_DB,
            "SELECT COUNT(*) as c FROM system_logs WHERE timestamp >= ? AND "
            "event_type IN ('Wrong Password','Whitelist Rejected','USB Disabled')",
            (since_today,), fetchone=True
        )["c"]

        total_logs = execute_query(LOGS_DB, "SELECT COUNT(*) as c FROM system_logs", fetchone=True)["c"]
        intruder_attempts = execute_query(LOGS_DB, "SELECT COUNT(*) as c FROM intruder_attempts", fetchone=True)["c"]
        blocked_devices = execute_query(
            LOGS_DB, "SELECT COUNT(*) as c FROM usb_events WHERE trusted = 0 AND event_type='CONNECTED'", fetchone=True
        )["c"]

        status_color = styles.ACCENT_GREEN if usb_status == "ENABLED" else styles.ACCENT_RED

        cards = [
            ("USB Status", usb_status, status_color),
            ("Connected Devices", len(connected_devices), styles.ACCENT),
            ("Total Logs", total_logs, styles.ACCENT),
            ("Today's Alerts", today_alerts, styles.ACCENT_YELLOW),
            ("Intruder Attempts", intruder_attempts, styles.ACCENT_RED),
            ("Whitelisted Devices", len(trusted), styles.ACCENT_GREEN),
            ("Blocked Devices", blocked_devices, styles.ACCENT_RED),
            ("Current User", self.username, styles.TEXT_PRIMARY),
        ]

        for i, (title, value, color) in enumerate(cards):
            card = self._stat_card(self.cards_frame, title, value, color)
            card.grid(row=i // 4, column=i % 4, padx=8, pady=8, sticky="nsew")

        for c in range(4):
            self.cards_frame.grid_columnconfigure(c, weight=1)

        tk.Label(self.activity_frame, text="Recent Activity", font=styles.FONT_HEADING,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w", pady=(10, 8))

        recent = execute_query(LOGS_DB, "SELECT * FROM system_logs ORDER BY id DESC LIMIT 10", fetch=True)
        list_frame = tk.Frame(self.activity_frame, bg=styles.BG_PANEL)
        list_frame.pack(fill="both", expand=True)

        for row in recent:
            item = tk.Frame(list_frame, bg=styles.BG_PANEL, pady=6, padx=12)
            item.pack(fill="x")
            tk.Label(item, text=row["event_type"], font=styles.FONT_BODY, width=18, anchor="w",
                     bg=styles.BG_PANEL, fg=styles.ACCENT).pack(side="left")
            tk.Label(item, text=row["description"], font=styles.FONT_BODY, anchor="w",
                     bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(side="left", fill="x", expand=True)
            tk.Label(item, text=row["timestamp"], font=styles.FONT_BODY, anchor="e",
                     bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(side="right")
