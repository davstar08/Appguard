"""Makes AppGuard's tray app start automatically when Windows logs in.

Works by creating (or removing) a .lnk shortcut in the user's Startup
folder - the same mechanism Windows' own "Startup Apps" settings page
manages, so it shows up there too and the user can always turn it off
from Windows itself even if AppGuard is not running.
"""

import os
import sys
from pathlib import Path

from windows_manager import ps_quote, run_powershell


SHORTCUT_NAME = "AppGuard.lnk"


def _startup_folder():

    appdata = os.environ.get("APPDATA")

    if not appdata:
        return None

    return (
        Path(appdata) / "Microsoft" / "Windows" /
        "Start Menu" / "Programs" / "Startup"
    )


def _shortcut_path():

    folder = _startup_folder()

    return folder / SHORTCUT_NAME if folder else None


def _pythonw_path():
    """Prefer pythonw.exe so no console window appears at login."""

    exe = Path(sys.executable)
    candidate = exe.with_name("pythonw.exe")

    return candidate if candidate.exists() else exe


def _tray_script_path():
    return Path(__file__).resolve().parent / "tray.py"


def is_enabled():
    """True if AppGuard is currently set to start with Windows."""

    path = _shortcut_path()

    return path is not None and path.exists()


def enable_start_with_windows():
    """Create the Startup shortcut. Returns (success, message)."""

    path = _shortcut_path()

    if path is None:
        return False, "Could not find the Windows Startup folder."

    script_path = _tray_script_path()

    if not script_path.exists():
        return False, (
            "tray.py was not found next to the other AppGuard files."
        )

    command = (
        "$shell = New-Object -ComObject WScript.Shell; "
        f"$shortcut = $shell.CreateShortcut({ps_quote(path)}); "
        f"$shortcut.TargetPath = {ps_quote(_pythonw_path())}; "
        f"$shortcut.Arguments = {ps_quote(str(script_path))}; "
        f"$shortcut.WorkingDirectory = {ps_quote(script_path.parent)}; "
        "$shortcut.Save()"
    )

    run_powershell(command)

    if not path.exists():
        return False, (
            "Windows would not let AppGuard create a Startup shortcut."
        )

    return True, "AppGuard will now start automatically when you log in."


def disable_start_with_windows():
    """Remove the Startup shortcut. Returns (success, message)."""

    path = _shortcut_path()

    if path is None or not path.exists():
        return True, "AppGuard was not starting with Windows."

    try:
        path.unlink()

    except OSError as error:
        return False, f"Could not remove the Startup shortcut: {error}"

    return True, "AppGuard will no longer start automatically."
