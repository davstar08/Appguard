import startup_manager as sm


def _point_at_fake_tray(monkeypatch, tmp_path):
    tray = tmp_path / "tray.py"
    tray.write_text("# fake tray entry point")
    monkeypatch.setattr(sm, "_tray_script_path", lambda: tray)


def test_disabled_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))

    assert not sm.is_enabled()


def test_enable_creates_shortcut_when_powershell_succeeds(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _point_at_fake_tray(monkeypatch, tmp_path)

    def fake_run_powershell(command):
        # Simulate PowerShell actually having created the shortcut.
        folder = sm._startup_folder()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / sm.SHORTCUT_NAME).write_text("shortcut")
        return ""

    monkeypatch.setattr(sm, "run_powershell", fake_run_powershell)

    success, message = sm.enable_start_with_windows()

    assert success
    assert sm.is_enabled()


def test_enable_reports_failure_when_nothing_was_created(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    _point_at_fake_tray(monkeypatch, tmp_path)
    monkeypatch.setattr(sm, "run_powershell", lambda command: None)

    success, message = sm.enable_start_with_windows()

    assert not success
    assert not sm.is_enabled()


def test_enable_fails_fast_when_tray_script_is_missing(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(sm, "_tray_script_path", lambda: tmp_path / "missing.py")

    success, message = sm.enable_start_with_windows()

    assert not success
    assert "tray.py" in message


def test_disable_removes_an_existing_shortcut(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))

    folder = sm._startup_folder()
    folder.mkdir(parents=True)
    (folder / sm.SHORTCUT_NAME).write_text("shortcut")

    success, _ = sm.disable_start_with_windows()

    assert success
    assert not sm.is_enabled()


def test_disable_when_there_is_nothing_to_remove(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))

    success, _ = sm.disable_start_with_windows()

    assert success
