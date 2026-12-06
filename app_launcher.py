"""Starts an application on behalf of the user."""

import subprocess
from pathlib import Path


def launch_application(app_path):
    """Launch an .exe file.

    Returns (success, message, process). *process* is the
    subprocess.Popen handle on success, so a caller can pass its pid
    to the watcher's trust() method; it is None on failure.

    Note: this uses subprocess.Popen rather than os.startfile so that
    the pid is available for that handshake. An application whose
    manifest demands "requireAdministrator" may fail to start this way
    (Windows needs ShellExecute for the elevation prompt in that case)
    - right-click -> Run as administrator still works for those.
    """

    path = Path(app_path)

    if not path.is_file():
        return False, "Application file does not exist.", None

    if path.suffix.lower() != ".exe":
        return False, "Invalid application file.", None

    try:
        process = subprocess.Popen(
            [str(path)],
            cwd=str(path.parent)
        )

        return True, "Application launched successfully.", process

    except OSError as error:
        return False, f"Unable to launch application: {error}", None


def launch_store_app(app_id):
    """Launch a Microsoft Store app by its AppUserModelID.

    Store apps are activated through Windows itself rather than run
    directly, so there is no process handle to return here the way
    launch_application() returns one - the real app process starts
    separately, under Windows' own management.
    """

    try:
        subprocess.Popen([
            "explorer.exe",
            f"shell:appsFolder\\{app_id}"
        ])

        return True, "Application launched successfully."

    except OSError as error:
        return False, f"Unable to launch application: {error}"
