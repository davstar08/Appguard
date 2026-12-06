"""Tests for store_apps.

Run `python test_store_apps.py` on Windows to see what AppGuard can
find among your installed Microsoft Store apps, and whether it can
resolve the first one's executable. If "Add Store App" in the
dashboard doesn't find what you expect, this is the place to check why
- paste its output back if something looks wrong.
"""

import json

import store_apps


def test_no_output_returns_empty_list(monkeypatch):
    monkeypatch.setattr(store_apps, "run_powershell", lambda command, timeout=15: None)

    assert store_apps.list_store_apps() == []


def test_a_single_result_still_comes_back_as_a_list(monkeypatch):
    monkeypatch.setattr(
        store_apps,
        "run_powershell",
        lambda command, timeout=15: json.dumps({
            "Name": "Calculator",
            "AppID": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",
            "Logo": None
        })
    )

    assert store_apps.list_store_apps() == [{
        "name": "Calculator",
        "app_id": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",
        "logo": None
    }]


def test_a_resolved_logo_path_is_kept(monkeypatch):
    monkeypatch.setattr(
        store_apps,
        "run_powershell",
        lambda command, timeout=15: json.dumps({
            "Name": "Calculator",
            "AppID": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",
            "Logo": "C:/Program Files/WindowsApps/.../Logo.scale-200.png"
        })
    )

    apps = store_apps.list_store_apps()

    assert apps[0]["logo"] == (
        "C:/Program Files/WindowsApps/.../Logo.scale-200.png"
    )


def test_a_non_string_logo_becomes_none(monkeypatch):
    monkeypatch.setattr(
        store_apps,
        "run_powershell",
        lambda command, timeout=15: json.dumps({
            "Name": "Calculator",
            "AppID": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",
            "Logo": 12345
        })
    )

    assert store_apps.list_store_apps()[0]["logo"] is None


def test_malformed_json_returns_empty_list(monkeypatch):
    monkeypatch.setattr(
        store_apps, "run_powershell", lambda command, timeout=15: "not json"
    )

    assert store_apps.list_store_apps() == []


def test_entries_missing_a_field_are_skipped(monkeypatch):
    monkeypatch.setattr(
        store_apps,
        "run_powershell",
        lambda command, timeout=15: json.dumps([
            {"Name": "Good App", "AppID": "Good.Package_abc!App", "Logo": None},
            {"Name": "Broken App"},
            {"AppID": "NoName.Package_abc!App"},
        ])
    )

    apps = store_apps.list_store_apps()

    assert apps == [{
        "name": "Good App",
        "app_id": "Good.Package_abc!App",
        "logo": None
    }]


def test_resolve_rejects_ids_without_an_exclamation_mark():
    path, error = store_apps.resolve_executable(
        "C:/Program Files/Thing/thing.exe"
    )

    assert path is None
    assert "Store app" in error


def test_resolve_reports_the_error_powershell_gives(monkeypatch):
    monkeypatch.setattr(
        store_apps,
        "run_powershell",
        lambda command, timeout=15: json.dumps({"error": "Package not found"})
    )

    path, error = store_apps.resolve_executable("Some.Package_abc123!App")

    assert path is None
    assert error == "Package not found"


def test_resolve_returns_a_path_on_success(monkeypatch):
    resolved = "C:/Program Files/WindowsApps/Some.Package/app.exe"

    monkeypatch.setattr(
        store_apps,
        "run_powershell",
        lambda command, timeout=15: json.dumps({"path": resolved})
    )

    path, error = store_apps.resolve_executable("Some.Package_abc123!App")

    assert path == resolved
    assert error is None


def test_resolve_handles_powershell_being_unreachable(monkeypatch):
    monkeypatch.setattr(store_apps, "run_powershell", lambda command, timeout=15: None)

    path, error = store_apps.resolve_executable("Some.Package_abc123!App")

    assert path is None
    assert "PowerShell" in error


if __name__ == "__main__":

    print("\n===== APPGUARD: MICROSOFT STORE APPS FOUND =====\n")

    found = store_apps.list_store_apps()

    if not found:
        print("None found (or PowerShell could not be reached).")

    else:
        for app in found:
            logo_note = app["logo"] or "(no icon found)"
            print(f"{app['name']}  ->  {app['app_id']}  |  {logo_note}")

        print(f"\nTrying to resolve the first one: {found[0]['name']}")

        resolved_path, resolve_error = store_apps.resolve_executable(
            found[0]["app_id"]
        )

        if resolved_path:
            print("Resolved executable:", resolved_path)
        else:
            print("Could not resolve it:", resolve_error)

    print("\n=================================================")
