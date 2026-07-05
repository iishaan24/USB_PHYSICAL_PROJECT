"""
about.py
About page: project/version/developer information.
"""

import tkinter as tk
from gui import styles

APP_VERSION = "1.0.0"
APP_NAME = "USB SecureShield"
COMPANY_NAME = "SecureShield Technologies"
SUPPORT_EMAIL = "support@secureshield.example.com"


class AboutPage(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=styles.BG_DARK)
        self._build_ui()

    def _build_ui(self):
        wrapper = tk.Frame(self, bg=styles.BG_DARK, padx=30, pady=24)
        wrapper.pack(fill="both", expand=True)

        tk.Label(wrapper, text="About", font=styles.FONT_TITLE,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w")
        tk.Label(wrapper, text="Application and developer information",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_DARK, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=(0, 20))

        card = tk.Frame(wrapper, bg=styles.BG_PANEL, padx=30, pady=30)
        card.pack(fill="x")

        tk.Label(card, text=APP_NAME, font=("Segoe UI", 22, "bold"),
                 bg=styles.BG_PANEL, fg=styles.ACCENT).pack(anchor="w")
        tk.Label(card, text="Intelligent USB Physical Security & Monitoring System",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=(0, 16))

        info_rows = [
            ("Version", APP_VERSION),
            ("Company", COMPANY_NAME),
            ("Developer", "IIshaan"),
            ("Employee ID", "N/A"),
            ("Support Email", SUPPORT_EMAIL),
        ]

        for label, value in info_rows:
            row = tk.Frame(card, bg=styles.BG_PANEL, pady=4)
            row.pack(fill="x")
            tk.Label(row, text=label + ":", width=16, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY).pack(side="left")
            tk.Label(row, text=value, anchor="w", font=styles.FONT_BODY,
                     bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY).pack(side="left")

        tk.Label(wrapper, text="© 2026 %s. All rights reserved." % COMPANY_NAME,
                 font=styles.FONT_BODY, bg=styles.BG_DARK, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=20)
