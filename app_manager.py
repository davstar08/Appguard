"""The list of applications AppGuard manages (apps.json)."""

from pathlib import Path

import lock_manager
import storage


APPS_FILE = storage.DATA_DIR / "apps.json"


def load_apps():
    """Return the saved applications, skipping any malformed entries.

    An entry may have an "app_id" field (a Microsoft Store app's
    AppUserModelID) alongside its "path", which the dashboard uses to
    launch it through Windows' own activation instead of running the
    file directly.
    """

    apps = storage.load_json(APPS_FILE, [])

    return [
        app for app in apps
        if isinstance(app, dict)
        and isinstance(app.get("name"), str)
        and isinstance(app.get("path"), str)
        and (app.get("app_id") is None or isinstance(app.get("app_id"), str))
    ]


def save_apps(apps):
    storage.save_json(APPS_FILE, apps)


def add_app(name, path):
    """Add an application. Returns (success, message)."""

    file_path = Path(path)

    if not file_path.is_file():
        return False, "The selected file does not exist."

    if file_path.suffix.lower() != ".exe":
        return False, "Please select a valid Windows executable."

    name = (name or "").strip() or file_path.stem
    selected = storage.normalize_path(file_path)

    apps = load_apps()

    for app in apps:
        if storage.normalize_path(app["path"]) == selected:
            return False, "This application has already been added."

    apps.append({
        "name": name,
        "path": str(file_path.resolve())
    })

    try:
        save_apps(apps)

    except OSError as error:
        return False, f"Could not save the application list: {error}"

    return True, "Application added successfully!"


def add_store_app(name, app_id, exe_path):
    """Add an app installed through the Microsoft Store.

    Unlike add_app(), the exe lives inside a system-protected folder
    whose contents AppGuard may not be able to confirm from here, so
    an unreadable path is not treated as a failure - only a missing
    name or app_id is. Duplicates are detected by app_id rather than
    by path, since the path was resolved separately and two entries
    could disagree slightly on its exact form.
    """

    if not app_id:
        return False, "No Microsoft Store app was selected."

    name = (name or "").strip() or app_id
    apps = load_apps()

    for app in apps:
        if app.get("app_id") == app_id:
            return False, "This application has already been added."

    apps.append({
        "name": name,
        "path": str(exe_path),
        "app_id": app_id
    })

    try:
        save_apps(apps)

    except OSError as error:
        return False, f"Could not save the application list: {error}"

    return True, "Application added successfully!"


def remove_app(path):
    """Remove an application and its protection setting.

    Returns True if something was removed.
    """

    target = storage.normalize_path(path)
    apps = load_apps()

    remaining = [
        app for app in apps
        if storage.normalize_path(app["path"]) != target
    ]

    if len(remaining) == len(apps):
        return False

    save_apps(remaining)
    lock_manager.forget_application(path)

    return True


def check_app_status(path):

    if Path(path).is_file():
        return "Available"

    return "Missing"
