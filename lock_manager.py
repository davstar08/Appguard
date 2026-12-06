"""Remembers which applications are marked as protected (locks.json)."""

import storage


LOCKS_FILE = storage.DATA_DIR / "locks.json"


def load_locks():
    """Return {normalized_path: bool}.

    Keys are normalized when loading, so entries written by older
    versions of AppGuard (different slashes or letter case) still match.
    """

    raw = storage.load_json(LOCKS_FILE, {})

    return {
        storage.normalize_path(path): bool(value)
        for path, value in raw.items()
    }


def save_locks(locks):
    storage.save_json(LOCKS_FILE, locks)


def is_protected(app_path):

    return load_locks().get(storage.normalize_path(app_path), False)


def protect_application(app_path):

    locks = load_locks()
    locks[storage.normalize_path(app_path)] = True
    save_locks(locks)


def unprotect_application(app_path):

    locks = load_locks()
    locks.pop(storage.normalize_path(app_path), None)
    save_locks(locks)


def toggle_protection(app_path):
    """Flip protection and return the new state."""

    if is_protected(app_path):
        unprotect_application(app_path)
        return False

    protect_application(app_path)
    return True


def forget_application(app_path):
    """Remove every trace of *app_path* (used when an app is removed)."""

    unprotect_application(app_path)
