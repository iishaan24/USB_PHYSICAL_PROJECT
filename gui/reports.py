"""
reports.py
Reports page: generate Daily/Weekly/Monthly reports in PDF/Excel/CSV,
and optionally email them.
"""

import tkinter as tk
from tkinter import messagebox
import os
import webbrowser

from modules import report_generator, smtp_mail
from gui import styles


class ReportsPage(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=styles.BG_DARK)
        self.period_var = tk.StringVar(value="daily")
        self.format_var = tk.StringVar(value="pdf")
        self._build_ui()

    def _build_ui(self):
        wrapper = tk.Frame(self, bg=styles.BG_DARK, padx=30, pady=24)
        wrapper.pack(fill="both", expand=True)

        tk.Label(wrapper, text="Reports", font=styles.FONT_TITLE,
                 bg=styles.BG_DARK, fg=styles.TEXT_PRIMARY).pack(anchor="w")
        tk.Label(wrapper, text="Generate USB activity, user activity, and intruder reports",
                 font=styles.FONT_SUBTITLE, bg=styles.BG_DARK, fg=styles.TEXT_SECONDARY).pack(anchor="w", pady=(0, 20))

        form = tk.Frame(wrapper, bg=styles.BG_PANEL, padx=20, pady=20)
        form.pack(fill="x")

        tk.Label(form, text="Report Period", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY,
                 font=styles.FONT_BODY).grid(row=0, column=0, sticky="w", pady=6)
        period_frame = tk.Frame(form, bg=styles.BG_PANEL)
        period_frame.grid(row=0, column=1, sticky="w")
        for text, val in [("Daily", "daily"), ("Weekly", "weekly"), ("Monthly", "monthly")]:
            tk.Radiobutton(period_frame, text=text, variable=self.period_var, value=val,
                           bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY, selectcolor=styles.BG_CARD,
                           activebackground=styles.BG_PANEL, font=styles.FONT_BODY).pack(side="left", padx=6)

        tk.Label(form, text="Export Format", bg=styles.BG_PANEL, fg=styles.TEXT_SECONDARY,
                 font=styles.FONT_BODY).grid(row=1, column=0, sticky="w", pady=6)
        format_frame = tk.Frame(form, bg=styles.BG_PANEL)
        format_frame.grid(row=1, column=1, sticky="w")
        for text, val in [("PDF", "pdf"), ("Excel", "excel"), ("CSV", "csv")]:
            tk.Radiobutton(format_frame, text=text, variable=self.format_var, value=val,
                           bg=styles.BG_PANEL, fg=styles.TEXT_PRIMARY, selectcolor=styles.BG_CARD,
                           activebackground=styles.BG_PANEL, font=styles.FONT_BODY).pack(side="left", padx=6)

        btn_frame = tk.Frame(wrapper, bg=styles.BG_DARK)
        btn_frame.pack(fill="x", pady=16)

        gen_btn = tk.Button(btn_frame, text="Generate Report", command=self._generate)
        styles.style_button(gen_btn, bg=styles.ACCENT)
        gen_btn.pack(side="left", padx=(0, 10))

        self.result_label = tk.Label(wrapper, text="", bg=styles.BG_DARK, fg=styles.ACCENT_GREEN,
                                      font=styles.FONT_BODY, wraplength=600, justify="left")
        self.result_label.pack(anchor="w", pady=10)

        self.last_report_path = None

        actions_frame = tk.Frame(wrapper, bg=styles.BG_DARK)
        actions_frame.pack(fill="x")

        open_btn = tk.Button(actions_frame, text="Open Report Folder", command=self._open_folder)
        styles.style_button(open_btn, bg=styles.BG_CARD, fg=styles.TEXT_PRIMARY)
        open_btn.pack(side="left", padx=(0, 10))

        email_btn = tk.Button(actions_frame, text="Email Last Report", command=self._email_report)
        styles.style_button(email_btn, bg=styles.ACCENT_GREEN, fg="#FFFFFF")
        email_btn.pack(side="left")

    def _generate(self):
        period = self.period_var.get()
        fmt = self.format_var.get()

        try:
            if fmt == "pdf":
                path = report_generator.generate_pdf_report(period)
            elif fmt == "excel":
                path = report_generator.generate_excel_report(period)
            else:
                path = report_generator.generate_csv_report(period)

            self.last_report_path = path
            self.result_label.configure(text="Report generated: %s" % path, fg=styles.ACCENT_GREEN)
        except Exception as e:
            self.result_label.configure(text="Failed to generate report: %s" % e, fg=styles.ACCENT_RED)

    def _open_folder(self):
        try:
            webbrowser.open(report_generator.REPORT_DIR)
        except Exception as e:
            messagebox.showerror("Error", "Could not open reports folder: %s" % e, parent=self)

    def _email_report(self):
        if not self.last_report_path or not os.path.exists(self.last_report_path):
            messagebox.showwarning("No Report", "Generate a report first.", parent=self)
            return
        success, message = smtp_mail.send_daily_report(self.last_report_path)
        if success:
            messagebox.showinfo("Email", message, parent=self)
        else:
            messagebox.showerror("Email", message, parent=self)
