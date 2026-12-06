"""Tests for ProcessWatcher's matching/trust logic.

These use fake process objects instead of real ones, so they run the
same way on any OS and never actually suspend or kill anything.
"""

import pytest
from PySide6.QtWidgets import QApplication

import app_manager
import lock_manager
import watcher as watcher_module
from watcher import ProcessWatcher


@pytest.fixture(scope="session")
def qapp():
    # ProcessWatcher is a QObject and uses a QTimer and a Signal, both
    # of which need an application instance to exist.
    return QApplication.instance() or QApplication([])


class FakeProcess:
    """Stands in for psutil.Process in tests."""

    def __init__(self, pid, exe, create_time=0.0):
        self.pid = pid
        self.info = {"exe": exe, "create_time": create_time}
        self.suspended = False
        self.resumed = False
        self.killed = False

    def suspend(self):
        self.suspended = True

    def resume(self):
        self.resumed = True

    def kill(self):
        self.killed = True


def fake_process_iter(processes):
    def _iter(attrs=None):
        return list(processes)
    return _iter


def add_protected_app(fake_exe, name="Example"):
    app_manager.add_app(name, str(fake_exe))
    lock_manager.protect_application(fake_exe)


def test_ignores_unprotected_apps(qapp, monkeypatch, fake_exe):
    app_manager.add_app("Example", str(fake_exe))  # not protected

    proc = FakeProcess(pid=100, exe=str(fake_exe))
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    caught = []
    w = ProcessWatcher()
    w.suspicious_launch.connect(lambda p, n: caught.append((p, n)))

    w.start()

    assert not proc.suspended
    assert caught == []


def test_flags_protected_app_started_outside_appguard(
    qapp, monkeypatch, fake_exe
):
    add_protected_app(fake_exe, name="Example")

    proc = FakeProcess(pid=101, exe=str(fake_exe))
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    caught = []
    w = ProcessWatcher()
    w.suspicious_launch.connect(lambda p, n: caught.append((p, n)))

    w.start()

    assert proc.suspended
    assert caught == [(proc, "Example")]


def test_trusted_launch_is_not_flagged(qapp, monkeypatch, fake_exe):
    add_protected_app(fake_exe, name="Example")

    proc = FakeProcess(pid=102, exe=str(fake_exe), create_time=555.0)
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    caught = []
    w = ProcessWatcher()
    w.suspicious_launch.connect(lambda p, n: caught.append((p, n)))
    w.trust(pid=102, create_time=555.0)

    w.start()

    assert not proc.suspended
    assert caught == []


def test_trust_with_mismatched_create_time_is_not_honoured(
    qapp, monkeypatch, fake_exe
):
    # Guards against a stale trust entry matching a different process
    # that happens to reuse the same pid.
    add_protected_app(fake_exe, name="Example")

    proc = FakeProcess(pid=103, exe=str(fake_exe), create_time=999.0)
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    w = ProcessWatcher()
    w.trust(pid=103, create_time=1.0)  # a different, older process

    w.start()

    assert proc.suspended


def test_app_already_running_before_watcher_starts_is_caught(
    qapp, monkeypatch, fake_exe
):
    add_protected_app(fake_exe, name="Example")

    proc = FakeProcess(pid=104, exe=str(fake_exe))
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    caught = []
    w = ProcessWatcher()
    w.suspicious_launch.connect(lambda p, n: caught.append((p, n)))

    w.start()  # the "already open" app is present on the very first scan

    assert len(caught) == 1


def test_trust_path_for_lets_one_launch_through(qapp, monkeypatch, fake_exe):
    # Simulates a Microsoft Store app launch: there is no pid to trust
    # up front, so the dashboard trusts the path for a short window
    # before the real (unknown-pid) process shows up.
    add_protected_app(fake_exe, name="Example")

    proc = FakeProcess(pid=106, exe=str(fake_exe))
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    w = ProcessWatcher()
    w.trust_path_for(fake_exe, seconds=30)

    w.start()

    assert not proc.suspended


def test_trust_path_for_expires(qapp, monkeypatch, fake_exe):
    add_protected_app(fake_exe, name="Example")

    proc = FakeProcess(pid=107, exe=str(fake_exe))
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    fake_now = {"value": 1000.0}
    monkeypatch.setattr(
        watcher_module.time, "time", lambda: fake_now["value"]
    )

    w = ProcessWatcher()
    w.trust_path_for(fake_exe, seconds=5)

    fake_now["value"] += 10  # well past the 5-second window

    w.start()

    assert proc.suspended


def test_trust_path_for_is_consumed_after_one_use(qapp, monkeypatch, fake_exe):
    add_protected_app(fake_exe, name="Example")

    first = FakeProcess(pid=108, exe=str(fake_exe))
    second = FakeProcess(pid=109, exe=str(fake_exe))

    w = ProcessWatcher()
    w.trust_path_for(fake_exe, seconds=30)

    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([first])
    )
    w.start()
    assert not first.suspended

    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([second])
    )
    w._scan()
    assert second.suspended


def test_unprotecting_stops_new_flags(qapp, monkeypatch, fake_exe):
    add_protected_app(fake_exe, name="Example")
    lock_manager.unprotect_application(fake_exe)

    proc = FakeProcess(pid=105, exe=str(fake_exe))
    monkeypatch.setattr(
        watcher_module.psutil, "process_iter", fake_process_iter([proc])
    )

    w = ProcessWatcher()
    w.start()

    assert not proc.suspended
