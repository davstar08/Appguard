import database
import security
from security import (
    check_login,
    hash_password,
    validate_new_password,
    verify_password
)


def test_hash_and_verify():
    hashed = hash_password("CorrectHorse1")

    assert verify_password("CorrectHorse1", hashed)
    assert not verify_password("correcthorse1", hashed)


def test_damaged_hash_returns_false_instead_of_crashing():
    assert verify_password("anything", "not-a-real-hash") is False


def test_validate_new_password():
    assert validate_new_password("", "") is not None
    assert validate_new_password("        ", "        ") is not None
    assert validate_new_password("short", "short") is not None
    assert validate_new_password("long-enough", "different") is not None
    assert validate_new_password("long-enough", "long-enough") is None


def test_successful_login():
    database.save_password(hash_password("MyMasterPass"))

    assert check_login("MyMasterPass") == (True, None)


def test_login_without_a_password_set():
    success, message = check_login("whatever")

    assert not success
    assert "No master password" in message


def test_wrong_password_counts_down_attempts():
    database.save_password(hash_password("MyMasterPass"))

    success, message = check_login("nope")

    assert not success
    assert "4 attempt(s) left" in message


def test_lockout_after_too_many_failures(monkeypatch):
    clock = {"now": 1000.0}
    monkeypatch.setattr(security, "_now", lambda: clock["now"])

    database.save_password(hash_password("MyMasterPass"))

    for _ in range(security.MAX_FREE_ATTEMPTS):
        check_login("wrong")

    # Even the CORRECT password is refused while locked.
    success, message = check_login("MyMasterPass")
    assert not success
    assert "Try again in" in message

    # After the lockout expires the correct password works again.
    clock["now"] += security.BASE_LOCKOUT_SECONDS + 1

    assert check_login("MyMasterPass") == (True, None)
    assert database.get_login_state() == (0, 0)


def test_lockout_gets_longer_each_time(monkeypatch):
    clock = {"now": 1000.0}
    monkeypatch.setattr(security, "_now", lambda: clock["now"])

    database.save_password(hash_password("MyMasterPass"))

    for _ in range(security.MAX_FREE_ATTEMPTS):
        check_login("wrong")

    first_lock = database.get_login_state()[1] - clock["now"]

    clock["now"] += first_lock + 1
    check_login("wrong")

    second_lock = database.get_login_state()[1] - clock["now"]

    assert second_lock > first_lock
