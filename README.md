# USB SecureShield
### Intelligent USB Physical Security & Monitoring System

A professional Windows desktop application for enterprise-style USB physical
security: control USB mass-storage access, monitor device insertions/removals,
enforce a trusted-device whitelist, detect and photograph failed-login
intruders, and generate email alerts and PDF/Excel/CSV security reports.

---

## 1. Requirements

- **OS:** Windows 10 / 11
- **Python:** 3.9.x (do not use 3.10+ syntax features)
- **Privileges:** Administrator (required to modify the registry for USB
  enable/disable)
- **Webcam:** optional, required only for intruder snapshot capture

## 2. Project Structure

```
USB_SecureShield/
│
├── main.py                     # Application entry point
│
├── gui/
│   ├── styles.py                # Shared dark theme colors/fonts
│   ├── login.py                 # Login, Change Password, Forgot Password
│   ├── dashboard.py              # Sidebar shell + dashboard overview
│   ├── usb_control.py            # Enable/Disable/Check/Refresh USB
│   ├── whitelist.py               # Trusted device management
│   ├── reports.py                 # Report generation UI
│   ├── settings.py                 # SMTP + User Management (Admin)
│   └── about.py                     # About page
│
├── modules/
│   ├── authentication.py         # bcrypt login, lockout, user CRUD
│   ├── usb_manager.py             # High-level USB control + WMI device list
│   ├── registry_manager.py         # winreg USBSTOR Start value control
│   ├── whitelist_manager.py          # Trusted-device DB operations
│   ├── monitoring.py                  # Background USB insert/remove poller
│   ├── logger.py                       # SQLite + text + CSV logging
│   ├── snapshot.py                      # OpenCV webcam capture
│   ├── smtp_mail.py                      # Email alerts
│   ├── report_generator.py                # PDF / Excel / CSV reports
│   ├── password_generator.py               # secrets-based password generator
│   └── database.py                          # SQLite schema + query helper
│
├── database/
│   ├── users.db                 # users, smtp_settings, app_settings
│   └── usb_logs.db              # usb_events, whitelist, system_logs, intruder_attempts
│
├── logs/            # activity.log (text) and activity.csv
├── reports/         # Generated PDF/Excel/CSV reports
├── intruders/       # Captured intruder snapshots (Date_Time.jpg)
├── icons/           # (place .ico / png icons here)
├── assets/          # remember_me.json and other runtime assets
│
├── requirements.txt
└── README.md
```

## 3. Installation

```bash
# 1. Create and activate a virtual environment (Python 3.9)
python -m venv venv
venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
```

## 4. Running the Application

The app must be run as Administrator because it writes to
`HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\USBSTOR`.

**Option A — Right-click and Run as Administrator:**
Right-click `main.py` (or a `.bat` launcher) → "Run as administrator".

**Option B — From an elevated terminal:**
```bash
# Open Command Prompt / PowerShell "as Administrator", then:
cd USB_SecureShield
python main.py
```

If the app is not elevated, it will still run and let you log in and browse
the dashboard, but **USB Enable/Disable actions will fail** with a
permissions message, and a warning banner will be shown.

### Default login

On first run, if no users exist, a default administrator account is created
automatically:

```
Username: admin
Password: Admin@123   (shown once in a popup on first launch)
```

**Change this password immediately** via Settings → User Management or the
"Change Password" link on the login screen.

## 5. Database Schema

### users.db

**users**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| username | TEXT UNIQUE | |
| password_hash | TEXT | bcrypt hash |
| role | TEXT | 'Admin' or 'Employee' |
| is_active | INTEGER | 1/0, auto-disabled after 3 failed logins |
| failed_attempts | INTEGER | |
| created_at | TEXT | |
| last_login | TEXT | |

**smtp_settings**: smtp_server, smtp_port, sender_email, sender_password, receiver_email, use_tls

**app_settings**: snapshot_folder, theme, auto_backup, start_with_windows

### usb_logs.db

**usb_events**: device_name, vendor_id, product_id, serial_number, event_type
(CONNECTED/REMOVED), connection_time, removal_time, username, computer_name, trusted

**whitelist**: vendor_id, product_id, serial_number, device_name, owner, added_on

**system_logs**: event_type, description, username, computer_name, timestamp

**intruder_attempts**: username, computer_name, ip_address, failed_count, snapshot_path, timestamp

## 6. Core Feature: USB Enable / Disable

USB mass storage is controlled entirely via the standard Windows registry
value that governs whether the USBSTOR driver loads — the same mechanism
Windows itself and Group Policy "Removable Storage Access" settings use.
No `.bat` files or Device Manager APIs are involved; it is implemented purely
with the standard-library `winreg` module in `modules/registry_manager.py`.

```
Registry Path : HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\USBSTOR
Value Name    : Start
Enable USB    : Start = 3   (Manual — driver loads on demand)
Disable USB   : Start = 4   (Disabled — driver will not load)
```

Both the Enable and Disable buttons in the USB Control page require
re-entering the current user's password before the change is applied, and
every change is written to the system log and (if configured) emailed as an
alert.

> **Note:** Disabling USBSTOR blocks *newly connected* mass-storage devices
> from mounting. Devices already connected before the change may need to be
> unplugged and replugged for the new setting to take effect, which is
> expected Windows driver behavior.

## 7. Building a Standalone .exe (PyInstaller)

```bash
pyinstaller --noconfirm --onefile --windowed --uac-admin ^
  --name "USB_SecureShield" ^
  --add-data "gui;gui" ^
  --add-data "modules;modules" ^
  --add-data "icons;icons" ^
  --icon "icons\app_icon.ico" ^
  main.py
```

Notes:
- `--uac-admin` embeds a manifest that requests Administrator elevation
  automatically when the .exe is launched.
- `--windowed` suppresses the console window (remove it temporarily while
  debugging to see traceback output).
- The `database/`, `logs/`, `reports/`, and `intruders/` folders are created
  automatically at runtime relative to the executable's working directory.

## 8. Security Notes

- Passwords are hashed with **bcrypt** and never stored or logged in
  plaintext.
- All SQLite queries use parameterized statements to prevent injection.
- Accounts are automatically disabled after 3 consecutive failed logins.
- Every failed login attempt captures a webcam snapshot (if a camera is
  available) and logs the workstation IP address, for intruder forensics.
- SMTP credentials are stored locally in `users.db`; for production use,
  supply an app-specific password (e.g. Gmail App Password) rather than a
  primary account password.

## 9. Modules Not Fully Automatable in This Environment

- **Windows startup / auto-start toggle** and **auto-backup scheduling** are
  exposed as settings fields in the schema (`app_settings` table) — wire them
  to `winreg` Run-key entries or Task Scheduler as needed for your
  deployment.
- **WMI-based live device enumeration** requires `pywin32` + `WMI` installed
  and only functions on Windows; on other platforms it safely returns an
  empty list so the rest of the app remains testable.

## 10. License / About

See the in-app **About** page for version, company, and developer details
(editable in `gui/about.py`).
