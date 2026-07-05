"""
whitelist_manager.py
Manages the trusted-device whitelist (VID/PID/Serial based) stored in
usb_logs.db.
"""

from modules.database import LOGS_DB, execute_query
from modules.logger import log_event


def add_trusted_device(vendor_id, product_id, serial_number, device_name, owner):
    execute_query(
        LOGS_DB,
        "INSERT INTO whitelist (vendor_id, product_id, serial_number, device_name, owner) "
        "VALUES (?, ?, ?, ?, ?)",
        (vendor_id, product_id, serial_number, device_name, owner),
    )
    log_event(
        "Whitelist Accepted",
        "Device added to whitelist: %s (VID=%s PID=%s SN=%s) owner=%s"
        % (device_name, vendor_id, product_id, serial_number, owner),
    )
    return True, "Device added to whitelist."


def remove_trusted_device(entry_id):
    execute_query(LOGS_DB, "DELETE FROM whitelist WHERE id = ?", (entry_id,))
    log_event("Whitelist Updated", "Whitelist entry #%s removed" % entry_id)
    return True, "Device removed from whitelist."


def list_trusted_devices():
    return execute_query(LOGS_DB, "SELECT * FROM whitelist ORDER BY id DESC", fetch=True)


def is_trusted(vendor_id, product_id, serial_number):
    """
    Check whether a device matches an entry in the whitelist.
    Matching is done on VID + PID, and on Serial Number if the whitelist
    entry has one recorded.
    """
    rows = execute_query(
        LOGS_DB,
        "SELECT * FROM whitelist WHERE vendor_id = ? AND product_id = ?",
        (vendor_id, product_id),
        fetch=True,
    )
    if not rows:
        return False

    for row in rows:
        stored_serial = (row["serial_number"] or "").strip()
        if not stored_serial:
            # No serial required - VID/PID match is enough
            return True
        if stored_serial == (serial_number or "").strip():
            return True

    return False
