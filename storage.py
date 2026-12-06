"""Shared helpers used by every AppGuard module that touches disk.

* DATA_DIR       - where appguard.db and the .json files live
* normalize_path - one consistent way to compare Windows paths
* load_json / save_json - safe JSON reading and *atomic* writing
"""

import json
import os
import tempfile
from pathlib import Path


# By default data lives next to the code (same as before). Set the
# APPGUARD_DATA_DIR environment variable to keep it somewhere else.
DATA_DIR = Path(
    os.environ.get("APPGUARD_DATA_DIR")
    or Path(__file__).resolve().parent
)


def normalize_path(path):
    """Return a canonical form of *path* for comparisons.

    On Windows this makes "C:/Users/x/App.exe" and "c:\\users\\x\\app.exe"
    the same key. Every module that compares paths must use this.
    """
    return os.path.normcase(os.path.abspath(str(path)))


def load_json(path, default):
    """Read JSON from *path*.

    Returns *default* when the file is missing or has the wrong type.
    A file that is not valid JSON is renamed to "<name>.corrupt" so the
    next save does not silently destroy it.
    """
    path = Path(path)

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

    except FileNotFoundError:
        return default

    except json.JSONDecodeError:
        try:
            os.replace(path, path.with_name(path.name + ".corrupt"))
        except OSError:
            pass
        return default

    except OSError:
        return default

    return data if isinstance(data, type(default)) else default


def save_json(path, data):
    """Write *data* as JSON without ever leaving a half-written file.

    The data goes to a temporary file first and is then swapped into
    place, so a crash or power cut cannot corrupt the real file.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    handle, temp_name = tempfile.mkstemp(
        dir=path.parent,
        prefix=path.name + ".",
        suffix=".tmp"
    )

    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_name, path)

    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise
