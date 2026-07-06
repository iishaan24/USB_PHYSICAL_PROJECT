"""
usb_manager.py
Higher-level USB control operations, built on top of registry_manager.
Also provides a snapshot of currently connected USB storage devices
using WMI (pywin32/wmi), for display in the dashboard.
"""

from modules import registry_manager, smtp_mail
from modules.logger import log_event

try:
    import wmi
except ImportError:
    wmi = None


def enable_usb(username="system"):
    success, message = registry_manager.set_usb_state(True, username=username)
    if success:
        email_success, email_message = smtp_mail.send_usb_enabled_email(username=username)
        if not email_success:
            return True, "%s Email notice failed: %s" % (message, email_message)
    return success, message


def disable_usb(username="system"):
    success, message = registry_manager.set_usb_state(False, username=username)
    if success:
        email_success, email_message = smtp_mail.send_usb_disabled_email(username=username)
        if not email_success:
            return True, "%s Email notice failed: %s" % (message, email_message)
    return success, message


def check_status():
    return registry_manager.get_usb_status()


def is_admin():
    return registry_manager.is_admin()


def list_connected_usb_devices():
    """
    Return a list of dicts describing currently connected USB storage
    devices, using WMI. Returns an empty list if WMI is unavailable
    (e.g. running on non-Windows for development).
    """
    devices = []
    if wmi is None:
        return devices

    try:
        c = wmi.WMI()
        for drive in c.Win32_DiskDrive():
            if drive.InterfaceType == "USB":
                devices.append({
                    "name": drive.Caption or "Unknown USB Device",
                    "device_id": drive.DeviceID,
                    "serial": (drive.SerialNumber or "").strip(),
                    "size_bytes": drive.Size,
                    "pnp_device_id": drive.PNPDeviceID,
                })
    except Exception as e:
        log_event("USB Query Error", "Failed to enumerate USB devices: %s" % e)

    return devices


def parse_vid_pid(pnp_device_id):
    """
    Extract VID and PID from a Windows PNPDeviceID string, e.g.:
    USBSTOR\\DISK&VEN_SANDISK&PROD_CRUZER&REV_1.00\\...
    or USB\\VID_0781&PID_5567\\...
    Returns (vid, pid) or (None, None) if not found.
    """
    vid, pid = None, None
    if not pnp_device_id:
        return vid, pid

    parts = pnp_device_id.upper()
    if "VID_" in parts:
        try:
            vid = parts.split("VID_")[1][:4]
        except IndexError:
            pass
    if "PID_" in parts:
        try:
            pid = parts.split("PID_")[1][:4]
        except IndexError:
            pass
    return vid, pid
