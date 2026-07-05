"""
report_generator.py
Generates Daily / Weekly / Monthly security reports covering USB
activity, user activity, intruder attempts, and whitelist events.
Supports export to PDF (reportlab), Excel (openpyxl), and CSV.
"""

import os
import csv
from datetime import datetime, timedelta

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from modules.database import LOGS_DB, execute_query
from modules.logger import log_event

REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")

if not os.path.exists(REPORT_DIR):
    os.makedirs(REPORT_DIR)

PERIOD_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}


def _period_start(period):
    days = PERIOD_DAYS.get(period, 1)
    return (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")


def _gather_report_data(period):
    since = _period_start(period)

    usb_events = execute_query(
        LOGS_DB, "SELECT * FROM usb_events WHERE connection_time >= ? OR removal_time >= ? ORDER BY id DESC",
        (since, since), fetch=True
    )
    system_logs = execute_query(
        LOGS_DB, "SELECT * FROM system_logs WHERE timestamp >= ? ORDER BY id DESC", (since,), fetch=True
    )
    intruder_attempts = execute_query(
        LOGS_DB, "SELECT * FROM intruder_attempts WHERE timestamp >= ? ORDER BY id DESC", (since,), fetch=True
    )
    whitelist_events = [row for row in system_logs if row["event_type"] in ("Whitelist Accepted", "Whitelist Rejected")]

    return {
        "usb_events": usb_events,
        "system_logs": system_logs,
        "intruder_attempts": intruder_attempts,
        "whitelist_events": whitelist_events,
    }


def _timestamped_filename(period, ext):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(REPORT_DIR, "SecureShield_%s_Report_%s.%s" % (period.capitalize(), ts, ext))


def generate_csv_report(period="daily"):
    data = _gather_report_data(period)
    filepath = _timestamped_filename(period, "csv")

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["=== USB ACTIVITY ==="])
        writer.writerow(["Device", "VID", "PID", "Serial", "Event", "Time", "User", "Computer", "Trusted"])
        for row in data["usb_events"]:
            writer.writerow([
                row["device_name"], row["vendor_id"], row["product_id"], row["serial_number"],
                row["event_type"], row["connection_time"] or row["removal_time"],
                row["username"], row["computer_name"], row["trusted"],
            ])

        writer.writerow([])
        writer.writerow(["=== SYSTEM / USER ACTIVITY ==="])
        writer.writerow(["Event Type", "Description", "Username", "Computer", "Timestamp"])
        for row in data["system_logs"]:
            writer.writerow([row["event_type"], row["description"], row["username"], row["computer_name"], row["timestamp"]])

        writer.writerow([])
        writer.writerow(["=== INTRUDER ATTEMPTS ==="])
        writer.writerow(["Username", "Computer", "IP Address", "Failed Count", "Snapshot", "Timestamp"])
        for row in data["intruder_attempts"]:
            writer.writerow([row["username"], row["computer_name"], row["ip_address"], row["failed_count"], row["snapshot_path"], row["timestamp"]])

    log_event("Report Generated", "%s CSV report generated: %s" % (period, filepath))
    return filepath


def generate_excel_report(period="daily"):
    data = _gather_report_data(period)
    filepath = _timestamped_filename(period, "xlsx")

    wb = Workbook()
    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    def write_sheet(ws, title, headers, rows):
        ws.title = title
        ws.append(headers)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
        for row in rows:
            ws.append(row)
        for col in ws.columns:
            max_len = max((len(str(c.value)) if c.value else 0) for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 40)

    ws1 = wb.active
    write_sheet(
        ws1, "USB Activity",
        ["Device", "VID", "PID", "Serial", "Event", "Time", "User", "Computer", "Trusted"],
        [[r["device_name"], r["vendor_id"], r["product_id"], r["serial_number"], r["event_type"],
          r["connection_time"] or r["removal_time"], r["username"], r["computer_name"], r["trusted"]]
         for r in data["usb_events"]],
    )

    ws2 = wb.create_sheet()
    write_sheet(
        ws2, "System Activity",
        ["Event Type", "Description", "Username", "Computer", "Timestamp"],
        [[r["event_type"], r["description"], r["username"], r["computer_name"], r["timestamp"]]
         for r in data["system_logs"]],
    )

    ws3 = wb.create_sheet()
    write_sheet(
        ws3, "Intruder Attempts",
        ["Username", "Computer", "IP Address", "Failed Count", "Snapshot", "Timestamp"],
        [[r["username"], r["computer_name"], r["ip_address"], r["failed_count"], r["snapshot_path"], r["timestamp"]]
         for r in data["intruder_attempts"]],
    )

    wb.save(filepath)
    log_event("Report Generated", "%s Excel report generated: %s" % (period, filepath))
    return filepath


def generate_pdf_report(period="daily"):
    data = _gather_report_data(period)
    filepath = _timestamped_filename(period, "pdf")

    doc = SimpleDocTemplate(filepath, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("USB SecureShield - %s Security Report" % period.capitalize(), styles["Title"]))
    elements.append(Paragraph("Generated: %s" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"), styles["Normal"]))
    elements.append(Spacer(1, 16))

    def add_table(title, headers, rows, max_rows=40):
        elements.append(Paragraph(title, styles["Heading2"]))
        table_data = [headers] + [list(map(str, r)) for r in rows[:max_rows]]
        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 14))

    add_table(
        "USB Activity",
        ["Device", "VID", "PID", "Event", "Time", "User", "Trusted"],
        [[r["device_name"], r["vendor_id"], r["product_id"], r["event_type"],
          r["connection_time"] or r["removal_time"], r["username"], r["trusted"]]
         for r in data["usb_events"]],
    )

    add_table(
        "System / User Activity",
        ["Event Type", "Description", "User", "Timestamp"],
        [[r["event_type"], r["description"], r["username"], r["timestamp"]] for r in data["system_logs"]],
    )

    add_table(
        "Intruder Attempts",
        ["User", "Computer", "IP", "Failed Count", "Timestamp"],
        [[r["username"], r["computer_name"], r["ip_address"], r["failed_count"], r["timestamp"]]
         for r in data["intruder_attempts"]],
    )

    doc.build(elements)
    log_event("Report Generated", "%s PDF report generated: %s" % (period, filepath))
    return filepath
