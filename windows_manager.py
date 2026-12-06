"""Information about the Windows installation AppGuard is running on."""

import platform
import subprocess
import sys


# Stops a black console window from flashing up when AppGuard runs
# PowerShell from the GUI. The flag only exists / matters on Windows.
CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def ps_quote(value):
    """Safely wrap *value* in single quotes for a PowerShell command."""

    return "'" + str(value).replace("'", "''") + "'"


def run_powershell(command, timeout=15):
    """Run a PowerShell command.

    Returns the trimmed output, or None if PowerShell is missing,
    timed out, or the command failed.
    """

    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                command
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW
        )

    except (subprocess.TimeoutExpired, OSError):
        return None

    if result.returncode != 0:
        return None

    return result.stdout.strip()


def get_windows_build():
    """Return the Windows build number (e.g. 22631), or None."""

    getter = getattr(sys, "getwindowsversion", None)

    if getter is not None:
        return getter().build

    try:
        return int(platform.version().split(".")[-1])

    except ValueError:
        return None


def get_windows_family():
    """Return "Windows 11", "Windows 10" or "Unknown"."""

    build = get_windows_build()

    if build is None:
        return "Unknown"

    if build >= 22000:
        return "Windows 11"

    if build >= 10240:
        return "Windows 10"

    return "Unknown"


def get_windows_version():

    build = get_windows_build()
    family = get_windows_family()

    if build is None:
        return "Unknown Windows Version"

    if family == "Unknown":
        return f"Unknown Windows Version (Build {build})"

    return f"{family} (Build {build})"


def get_windows_name():
    return platform.system()


def get_architecture():
    return platform.machine()


def get_windows_edition():
    """Return the edition, e.g. "Windows 11 Pro".

    Uses Win32_OperatingSystem, which is much faster than Get-ComputerInfo
    and already reports Windows 11 correctly.
    """

    caption = run_powershell(
        "(Get-CimInstance Win32_OperatingSystem).Caption"
    )

    if not caption:
        return "Unknown Windows Edition"

    return caption.replace("Microsoft ", "", 1).strip()


def get_system_information():

    return {
        "system": get_windows_name(),
        "version": get_windows_version(),
        "edition": get_windows_edition(),
        "architecture": get_architecture()
    }
