import app_manager
import lock_manager


def test_add_app(fake_exe):
    success, _ = app_manager.add_app("Example", str(fake_exe))

    assert success
    assert [a["name"] for a in app_manager.load_apps()] == ["Example"]


def test_rejects_missing_file(tmp_path):
    success, message = app_manager.add_app("Ghost", str(tmp_path / "x.exe"))

    assert not success
    assert "does not exist" in message


def test_rejects_non_exe(tmp_path):
    text_file = tmp_path / "notes.txt"
    text_file.write_text("hi")

    success, message = app_manager.add_app("Notes", str(text_file))

    assert not success
    assert "executable" in message


def test_rejects_duplicates(fake_exe):
    app_manager.add_app("Example", str(fake_exe))

    success, message = app_manager.add_app("Again", str(fake_exe))

    assert not success
    assert "already been added" in message


def test_blank_name_falls_back_to_file_name(fake_exe):
    app_manager.add_app("   ", str(fake_exe))

    assert app_manager.load_apps()[0]["name"] == "Example"


def test_remove_app_also_removes_its_lock(fake_exe):
    app_manager.add_app("Example", str(fake_exe))
    lock_manager.protect_application(fake_exe)

    assert app_manager.remove_app(str(fake_exe)) is True

    assert app_manager.load_apps() == []
    assert not lock_manager.is_protected(fake_exe)


def test_remove_unknown_app_returns_false(tmp_path):
    assert app_manager.remove_app(str(tmp_path / "nothing.exe")) is False


def test_malformed_entries_are_ignored(isolated_data):
    (isolated_data / "apps.json").write_text(
        '[{"name": "Good", "path": "C:/good.exe"}, {"oops": 1}, 5]',
        encoding="utf-8"
    )

    assert [a["name"] for a in app_manager.load_apps()] == ["Good"]


def test_check_app_status(fake_exe, tmp_path):
    assert app_manager.check_app_status(str(fake_exe)) == "Available"
    assert app_manager.check_app_status(str(tmp_path / "gone.exe")) == "Missing"


def test_add_store_app(tmp_path):
    success, _ = app_manager.add_store_app(
        "Calculator",
        "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App",
        str(tmp_path / "WindowsApps" / "Calculator" / "Calculator.exe")
    )

    assert success

    apps = app_manager.load_apps()
    assert apps[0]["name"] == "Calculator"
    assert apps[0]["app_id"] == "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"


def test_add_store_app_rejects_duplicates_by_app_id(tmp_path):
    app_id = "Some.Package_abc123!App"

    app_manager.add_store_app("First Name", app_id, str(tmp_path / "a.exe"))
    success, message = app_manager.add_store_app(
        "Different Name", app_id, str(tmp_path / "b.exe")
    )

    assert not success
    assert "already been added" in message


def test_add_store_app_blank_name_falls_back_to_app_id():
    app_id = "Some.Package_abc123!App"

    app_manager.add_store_app("   ", app_id, "C:/wherever/app.exe")

    assert app_manager.load_apps()[0]["name"] == app_id


def test_add_store_app_requires_an_app_id():
    success, message = app_manager.add_store_app("Name", "", "C:/app.exe")

    assert not success
    assert "No Microsoft Store app" in message


def test_malformed_app_id_entries_are_ignored(isolated_data):
    (isolated_data / "apps.json").write_text(
        '[{"name": "Good", "path": "C:/good.exe", "app_id": 5}]',
        encoding="utf-8"
    )

    assert app_manager.load_apps() == []
