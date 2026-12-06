import database
from security import hash_password, verify_password


def test_no_password_at_first():
    assert database.get_password_hash() is None


def test_save_and_read_password():
    stored = hash_password("AppGuard123")
    database.save_password(stored)

    loaded = database.get_password_hash()

    assert loaded == stored
    assert verify_password("AppGuard123", loaded)
    assert not verify_password("wrong-password", loaded)


def test_saving_again_replaces_the_old_password():
    database.save_password(hash_password("first-password"))
    database.save_password(hash_password("second-password"))

    loaded = database.get_password_hash()

    assert verify_password("second-password", loaded)
    assert not verify_password("first-password", loaded)


def test_login_state_round_trip():
    assert database.get_login_state() == (0, 0)

    database.set_login_state(3, 123.5)

    assert database.get_login_state() == (3, 123.5)


def test_new_password_resets_login_state():
    database.set_login_state(4, 999.0)
    database.save_password(hash_password("another-password"))

    assert database.get_login_state() == (0, 0)
