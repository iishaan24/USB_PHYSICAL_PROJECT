"""
registry_manager.py
Enables or disables the Windows USB Mass Storage driver (USBSTOR) by
modifying its Start value in the registry. This is the standard,
supported mechanism Windows itself uses to control whether the USBSTOR
driver loads for newly connected mass-storage devices, and is the same
control surface used by Group Policy ("Removable Storage Access") on
consumer/pro editions without GPO.

Registry path:
    HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Services\\USBSTOR

Start values:
    3 = Manual (driver loads on demand)  -> USB mass storage ENABLED
    4 = Disabled (driver will not load)  -> USB mass storage DISABLED

Administrator privileges are required to write to this registry key.
This module only ever touches the single 'Start' DWORD value under this
key -- it does not alter any other services or system settings.
"""

import ctypes
import sys

try:
    import winreg
except ImportError:
    winreg = None  # Allows import on non-Windows for development/testing

from modules.logger import log_event

USBSTOR_KEY_PATH = r"SYSTEM\CurrentControlSet\Services\USBSTOR"

START_ENABLED = 3
START_DISABLED = 4


def is_admin():
    """Check whether the current process has Administrator privileges."""
    if sys.platform != "win32":
        return False
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def _open_usbstor_key(writable=False):
    if winreg is None:
        raise RuntimeError("winreg is only available on Windows.")
    access = winreg.KEY_SET_VALUE | winreg.KEY_READ if writable else winreg.KEY_READ
    return winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, USBSTOR_KEY_PATH, 0, access)


def get_usb_status():
    """
    Returns 'ENABLED', 'DISABLED', or 'UNKNOWN' based on the current
    Start value of the USBSTOR service key.
    """
    try:
        with _open_usbstor_key(writable=False) as key:
            value, _ = winreg.QueryValueEx(key, "Start")
            if value == START_ENABLED:
                return "ENABLED"
            elif value == START_DISABLED:
                return "DISABLED"
            else:
                return "UNKNOWN (Start=%s)" % value
    except FileNotFoundError:
        return "UNKNOWN (key not found)"
    except Exception as e:
        return "ERROR (%s)" % e


def set_usb_state(enable, username="system"):
    """
    Enable or disable USB mass storage by writing the Start DWORD value.

    enable: True to enable (Start=3), False to disable (Start=4)
    Returns (success: bool, message: str)
    """
    if not is_admin():
        return False, "Administrator privileges are required to change USB state."

    target_value = START_ENABLED if enable else START_DISABLED

    try:
        with _open_usbstor_key(writable=True) as key:
            winreg.SetValueEx(key, "Start", 0, winreg.REG_DWORD, target_value)

        action = "USB Enabled" if enable else "USB Disabled"
        log_event(action, "USBSTOR Start value set to %d" % target_value, username=username)
        log_event(
            "Registry Changed",
            "HKLM\\%s\\Start -> %d" % (USBSTOR_KEY_PATH, target_value),
            username=username,
        )
        return True, "USB mass storage %s successfully." % ("enabled" if enable else "disabled")

    except PermissionError:
        return False, "Permission denied. Run the application as Administrator."
    except Exception as e:
        return False, "Failed to update registry: %s" % e
