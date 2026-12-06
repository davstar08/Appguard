"""Tests for get_compatibility_report().

Run `python test_compatibility.py` on Windows to print the real report.
"""

import compatibility_checker as checker


def test_report_has_every_field_even_without_powershell(monkeypatch):
    monkeypatch.setattr(checker, "run_powershell", lambda command: None)

    report = checker.get_compatibility_report()

    assert set(report) == {
        "Windows Version",
        "Build Number",
        "Architecture",
        "AppLocker Service",
        "AppLocker PowerShell Command",
        "AppLocker Policy",
    }
    assert report["AppLocker Service"] == "Unable to detect"
    assert report["AppLocker Policy"] == "No policy information returned"


def test_report_uses_powershell_output(monkeypatch):
    monkeypatch.setattr(checker, "run_powershell", lambda command: "Running")

    assert checker.check_applocker_service() == "Running"


if __name__ == "__main__":

    print("\n===== APPGUARD COMPATIBILITY REPORT =====\n")

    for item, value in checker.get_compatibility_report().items():
        print(f"{item}: {value}")

    print("\n=========================================")
