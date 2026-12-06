import json

import lock_manager
from lock_manager import (
    is_protected,
    protect_application,
    toggle_protection,
    unprotect_application
)


def test_protect_and_unprotect(fake_exe):
    assert not is_protected(fake_exe)

    protect_application(fake_exe)
    assert is_protected(fake_exe)

    unprotect_application(fake_exe)
    assert not is_protected(fake_exe)


def test_toggle_returns_new_state(fake_exe):
    assert toggle_protection(fake_exe) is True
    assert is_protected(fake_exe)

    assert toggle_protection(fake_exe) is False
    assert not is_protected(fake_exe)


def test_same_file_written_two_ways_is_one_entry(fake_exe):
    protect_application(str(fake_exe))

    # A path with a redundant "." segment points at the same file.
    same_file = str(fake_exe.parent / "." / fake_exe.name)

    assert is_protected(same_file)


def test_corrupt_locks_file_does_not_crash(isolated_data):
    (isolated_data / "locks.json").write_text("{ not json", encoding="utf-8")

    assert lock_manager.load_locks() == {}
    assert (isolated_data / "locks.json.corrupt").exists()


def test_saved_file_is_valid_json(fake_exe, isolated_data):
    protect_application(fake_exe)

    data = json.loads((isolated_data / "locks.json").read_text("utf-8"))

    assert list(data.values()) == [True]
