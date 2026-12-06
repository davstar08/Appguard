"""Tests for windows_manager.

Run `python test_windows.py` on Windows to print this PC's details.
"""

import subprocess

import windows_manager


def test_run_powershell_returns_none_when_powershell_is_missing(monkeypatch):

    def missing(*args, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(subprocess, "run", missing)

    assert windows_manager.run_powershell("anything") is None


def test_run_powershell_returns_none_on_failure(monkeypatch):

    class Failed:
        returncode = 1
        stdout = "ignored"

    monkeypatch.setattr(subprocess, "run", lambda *a, **k: Failed())

    assert windows_manager.run_powershell("anything") is None


def test_edition_removes_microsoft_prefix(monkeypatch):
    monkeypatch.setattr(
        windows_manager,
        "run_powershell",
        lambda command: "Microsoft Windows 11 Pro"
    )

    assert windows_manager.get_windows_edition() == "Windows 11 Pro"


def test_edition_falls_back_when_detection_fails(monkeypatch):
    monkeypatch.setattr(windows_manager, "run_powershell", lambda c: None)

    assert windows_manager.get_windows_edition() == "Unknown Windows Edition"


def test_family_from_build_number(monkeypatch):
    for build, expected in (
        (22631, "Windows 11"),
        (19045, "Windows 10"),
        (9600, "Unknown"),
        (None, "Unknown"),
    ):
        monkeypatch.setattr(windows_manager, "get_windows_build", lambda b=build: b)

        assert windows_manager.get_windows_family() == expected


if __name__ == "__main__":

    information = windows_manager.get_system_information()

    for key, value in information.items():
        print(key.capitalize(), ":", value)
