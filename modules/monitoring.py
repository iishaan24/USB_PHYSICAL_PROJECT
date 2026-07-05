"""
monitoring.py
Background thread that polls for USB storage device insertion/removal
events, logs them, checks them against the whitelist, and triggers
alerts for unknown devices.
"""

import threading
import time
import getpass
from datetime import datetime

from modules import usb_manager, whitelist_manager, smtp_mail
from modules.database import LOGS_DB, execute_query
from modules.logger import log_event, get_computer_name


class USBMonitor:
    """Polls connected USB devices at a fixed interval and reports changes."""

    def __init__(self, poll_interval=3, on_event=None):
        self.poll_interval = poll_interval
        self.on_event = on_event  # optional callback(event_dict) for GUI updates
        self._known_devices = {}
        self._running = False
        self._thread = None

    def start(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _run(self):
        # Prime known devices without emitting "connected" for pre-existing ones
        self._known_devices = self._snapshot_devices()

        while self._running:
            try:
                current = self._snapshot_devices()
                self._diff_and_handle(current)
                self._known_devices = current
            except Exception as e:
                log_event("Monitoring Error", "USB monitor loop error: %s" % e)
            time.sleep(self.poll_interval)

    def _snapshot_devices(self):
        devices = usb_manager.list_connected_usb_devices()
        snapshot = {}
        for d in devices:
            vid, pid = usb_manager.parse_vid_pid(d.get("pnp_device_id", ""))
            key = "%s|%s|%s" % (vid, pid, d.get("serial"))
            snapshot[key] = {
                "name": d.get("name"),
                "vid": vid,
                "pid": pid,
                "serial": d.get("serial"),
            }
        return snapshot

    def _diff_and_handle(self, current):
        username = getpass.getuser()
        computer = get_computer_name()

        # Newly connected devices
        for key, dev in current.items():
            if key not in self._known_devices:
                trusted = whitelist_manager.is_trusted(dev["vid"], dev["pid"], dev["serial"])
                execute_query(
                    LOGS_DB,
                    "INSERT INTO usb_events (device_name, vendor_id, product_id, serial_number, "
                    "event_type, connection_time, username, computer_name, trusted) "
                    "VALUES (?, ?, ?, ?, 'CONNECTED', ?, ?, ?, ?)",
                    (
                        dev["name"], dev["vid"], dev["pid"], dev["serial"],
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        username, computer, int(trusted),
                    ),
                )
                log_event("USB Inserted", "%s (VID=%s PID=%s SN=%s) trusted=%s" %
                          (dev["name"], dev["vid"], dev["pid"], dev["serial"], trusted), username=username)

                if not trusted:
                    log_event("Whitelist Rejected", "Untrusted device connected: %s" % dev["name"], username=username)
                    try:
                        smtp_mail.alert_unknown_usb(dev["name"], dev["vid"], dev["pid"], dev["serial"])
                    except Exception:
                        pass

                if self.on_event:
                    self.on_event({"type": "CONNECTED", "device": dev, "trusted": trusted})

        # Removed devices
        for key, dev in self._known_devices.items():
            if key not in current:
                execute_query(
                    LOGS_DB,
                    "INSERT INTO usb_events (device_name, vendor_id, product_id, serial_number, "
                    "event_type, removal_time, username, computer_name) "
                    "VALUES (?, ?, ?, ?, 'REMOVED', ?, ?, ?)",
                    (
                        dev["name"], dev["vid"], dev["pid"], dev["serial"],
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        username, computer,
                    ),
                )
                log_event("USB Removed", "%s (VID=%s PID=%s SN=%s)" %
                          (dev["name"], dev["vid"], dev["pid"], dev["serial"]), username=username)

                if self.on_event:
                    self.on_event({"type": "REMOVED", "device": dev})


def fetch_usb_events(limit=200):
    return execute_query(
        LOGS_DB, "SELECT * FROM usb_events ORDER BY id DESC LIMIT ?", (limit,), fetch=True
    )
