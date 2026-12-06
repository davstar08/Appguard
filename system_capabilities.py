"""What this computer lets AppGuard do.

Instead of guessing from the Windows edition (Microsoft removed the
edition checks for AppLocker in early 2023), this probes the real
things AppLocker needs: its PowerShell commands and its service.
"""

import ctypes
import sys

from compatibility_checker import (
    UNABLE,
    check_applocker_command,
    check_applocker_service,
    check_windows
)


def is_admin():
    """True when AppGuard is running with administrator rights."""

    if sys.platform != "win32":
        return False

    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())

    except (AttributeError, OSError):
        return False


def get_capabilities():
    """Return a dictionary describing what is possible on this PC."""

    windows_supported = check_windows() in ("Windows 10", "Windows 11")

    service_state = check_applocker_service()
    cmdlets_available = check_applocker_command() == "Available"
    service_present = service_state != UNABLE
    admin = is_admin()

    return {
        "windows_supported": windows_supported,
        "running_as_admin": admin,
        "applocker_commands_available": cmdlets_available,
        "applocker_service_present": service_present,
        "applocker_service_state": service_state,
        # Changing AppLocker policy needs administrator rights.
        "can_manage_applocker": (
            windows_supported
            and cmdlets_available
            and service_present
            and admin
        )
    }
