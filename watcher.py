"""Watches for protected applications being started outside AppGuard.

This is what makes protection apply to double-clicking an app in
Explorer or the Start menu, not just the dashboard's Launch button.

It runs on a Qt timer in the GUI thread rather than a background
thread. When it spots a match it suspends the process immediately and
shows the password dialog right there - no thread hand-off needed, and
nothing in the new process can run while the prompt is open.
"""

import time

import psutil
from PySide6.QtCore import QObject, QTimer, Signal

import storage
from app_manager import load_apps
from lock_manager import is_protected


POLL_INTERVAL_MS = 400


class ProcessWatcher(QObject):
    """Emits suspicious_launch(process, app_name) for an unrecognised
    start of a protected application.

    The process is already suspended by the time the signal fires -
    the handler must call process.resume() or process.kill().
    """

    suspicious_launch = Signal(object, str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self._timer = QTimer(self)
        self._timer.setInterval(POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._scan)

        self._known_pids = set()

        # pid -> create_time, for processes AppGuard itself launched.
        # create_time is compared (not just the pid) because PIDs get
        # reused by the OS once a process exits.
        self._trusted = {}

        # normalized_path -> expiry timestamp. Used for Microsoft
        # Store apps, which are launched through Windows' own
        # activation rather than a process AppGuard starts itself, so
        # there is no pid to hand to trust() - see trust_path_for().
        self._trusted_paths = {}

    def start(self):
        """Begin watching.

        Treats every currently running process as "new", so an app
        that was already open and marked protected gets caught too,
        not just ones started after this call.
        """

        self._known_pids = set()
        self._scan()
        self._timer.start()

    def stop(self):
        self._timer.stop()

    def is_running(self):
        return self._timer.isActive()

    def trust(self, pid, create_time):
        """Record that *pid* was launched by AppGuard itself.

        Call this right after launching a protected app from the
        dashboard, so the watcher does not immediately re-challenge
        the app it just unlocked.
        """

        self._trusted[pid] = create_time

    def trust_path_for(self, path, seconds=15):
        """Trust the next launch of *path* for a short window.

        Microsoft Store apps are launched through Windows' own
        activation (explorer.exe shell:appsFolder\\...) rather than a
        process AppGuard starts directly, so there is no pid available
        for trust(). This is a wider window than the pid-based check -
        anything matching *path* within it is let through once - but
        it is only used for the one app just launched from the
        dashboard, not for unrelated apps.
        """

        self._trusted_paths[storage.normalize_path(path)] = (
            time.time() + seconds
        )

    # ------------------------------------------------------------------

    def _scan(self):

        protected = self._protected_paths()

        current = {}

        for proc in psutil.process_iter(["pid", "exe", "create_time"]):
            current[proc.pid] = proc

        new_pids = set(current) - self._known_pids
        self._known_pids = set(current)

        # Forget trust for processes that are no longer running, and
        # drop any path-trust windows that have expired unused.
        self._trusted = {
            pid: create_time
            for pid, create_time in self._trusted.items()
            if pid in current
        }

        now = time.time()
        self._trusted_paths = {
            path: expiry
            for path, expiry in self._trusted_paths.items()
            if expiry > now
        }

        if not protected:
            return

        for pid in new_pids:
            self._check_process(current[pid], protected)

    def _check_process(self, proc, protected):

        try:
            exe = proc.info["exe"]
            create_time = proc.info["create_time"]

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return

        if not exe:
            return

        key = storage.normalize_path(exe)
        app_name = protected.get(key)

        if app_name is None:
            return

        trusted_create_time = self._trusted.pop(proc.pid, None)

        if (
            trusted_create_time is not None
            and abs(trusted_create_time - create_time) < 2
        ):
            return

        path_trust_expiry = self._trusted_paths.pop(key, None)

        if path_trust_expiry is not None and time.time() < path_trust_expiry:
            return

        try:
            proc.suspend()

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return

        self.suspicious_launch.emit(proc, app_name)

    @staticmethod
    def _protected_paths():
        """Return {normalized_path: app_name} for every protected app."""

        paths = {}

        for app in load_apps():
            if is_protected(app["path"]):
                paths[storage.normalize_path(app["path"])] = app["name"]

        return paths
