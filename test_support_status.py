"""Tests for get_support_status().

Run `python test_support_status.py` on Windows to see the real result
for this computer.
"""

import compatibility_checker as checker


def _pretend(monkeypatch, family, build):
    monkeypatch.setattr(checker, "get_windows_family", lambda: family)
    monkeypatch.setattr(checker, "get_windows_build", lambda: build)


def test_windows_11_is_supported(monkeypatch):
    _pretend(monkeypatch, "Windows 11", 22631)

    assert checker.get_support_status()["status"] == "Supported"


def test_old_windows_10_is_limited(monkeypatch):
    _pretend(monkeypatch, "Windows 10", 18363)

    assert checker.get_support_status()["status"] == "Limited"


def test_unknown_system_is_unsupported(monkeypatch):
    _pretend(monkeypatch, "Unknown", None)

    assert checker.get_support_status()["status"] == "Unsupported"


if __name__ == "__main__":

    result = checker.get_support_status()

    print("\n===== APPGUARD SUPPORT STATUS =====\n")
    print("Status:", result["status"])
    print("Message:", result["message"])
    print("\n===================================\n")
