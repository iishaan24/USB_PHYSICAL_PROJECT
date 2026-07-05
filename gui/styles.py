"""
styles.py
Shared dark-theme color palette and fonts used across all GUI windows.
"""

BG_DARK = "#0F172A"
BG_PANEL = "#1E293B"
BG_CARD = "#273449"
ACCENT = "#38BDF8"
ACCENT_GREEN = "#22C55E"
ACCENT_RED = "#EF4444"
ACCENT_YELLOW = "#F59E0B"
TEXT_PRIMARY = "#F1F5F9"
TEXT_SECONDARY = "#94A3B8"
BORDER = "#334155"

FONT_TITLE = ("Segoe UI", 20, "bold")
FONT_SUBTITLE = ("Segoe UI", 12)
FONT_HEADING = ("Segoe UI", 14, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BUTTON = ("Segoe UI", 10, "bold")
FONT_MONO = ("Consolas", 9)


def style_button(btn, bg=ACCENT, fg="#04121C", hover_bg=None):
    """Apply consistent rounded/flat styling and hover effect to a tk.Button."""
    hover_bg = hover_bg or bg
    btn.configure(
        bg=bg, fg=fg, activebackground=hover_bg, activeforeground=fg,
        font=FONT_BUTTON, relief="flat", bd=0, cursor="hand2",
        padx=14, pady=8,
    )
