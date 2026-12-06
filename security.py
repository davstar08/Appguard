"""Password hashing, password rules and brute-force protection."""

import math
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

import database


MIN_PASSWORD_LENGTH = 8

# After this many wrong passwords in a row the login locks temporarily.
MAX_FREE_ATTEMPTS = 5
BASE_LOCKOUT_SECONDS = 30
MAX_LOCKOUT_SECONDS = 15 * 60

hasher = PasswordHasher()


def _now():
    # A separate function so tests can control the clock.
    return time.time()


def hash_password(password):
    return hasher.hash(password)


def verify_password(password, stored_hash):
    """True if *password* matches *stored_hash*, otherwise False.

    A damaged or unrecognised hash also returns False instead of
    crashing the program.
    """

    try:
        return hasher.verify(stored_hash, password)

    except (VerificationError, InvalidHashError):
        return False


def validate_new_password(password, confirmation):
    """Return an error message, or None if the new password is acceptable."""

    if not password.strip():
        return "The password cannot be empty."

    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Use at least {MIN_PASSWORD_LENGTH} characters."

    if password != confirmation:
        return "Your passwords do not match."

    return None


def lockout_remaining():
    """Seconds left on the current lockout (0 when not locked)."""

    _, locked_until = database.get_login_state()

    return max(0, math.ceil(locked_until - _now()))


def check_login(password):
    """Check the master password with lockout protection.

    Returns (success, message). *message* explains a failure and is
    None on success.
    """

    remaining = lockout_remaining()

    if remaining:
        return False, (
            "Too many incorrect attempts. "
            f"Try again in {remaining} seconds."
        )

    stored_hash = database.get_password_hash()

    if stored_hash is None:
        return False, "No master password was found."

    if verify_password(password, stored_hash):

        database.set_login_state(0, 0.0)

        # Quietly upgrade old hashes if the Argon2 defaults get stronger.
        if hasher.check_needs_rehash(stored_hash):
            database.save_password(hash_password(password))

        return True, None

    failed, _ = database.get_login_state()
    failed += 1

    if failed >= MAX_FREE_ATTEMPTS:

        # 30s, 60s, 120s ... up to 15 minutes.
        extra = min(failed - MAX_FREE_ATTEMPTS, 10)
        delay = min(
            BASE_LOCKOUT_SECONDS * (2 ** extra),
            MAX_LOCKOUT_SECONDS
        )

        database.set_login_state(failed, _now() + delay)

        return False, (
            "Incorrect master password. "
            f"Locked for {delay} seconds."
        )

    database.set_login_state(failed, 0.0)

    left = MAX_FREE_ATTEMPTS - failed

    return False, (
        "Incorrect master password. "
        f"{left} attempt(s) left before a temporary lock."
    )
