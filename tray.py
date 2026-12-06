"""AppGuard's tray app - the process meant to run all the time.

It starts the ProcessWatcher immediately (so protection is active as
soon as you log in to Windows, even before you open the dashboard) and
lets you open or quit AppGuard from its tray icon.

Run this file (instead of main.py) once "Start protection with
Windows" is turned on in the dashboard - that setting points Windows
at this file.
"""

import sys

import psutil
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QMenu,
    QMessageBox,
    QSystemTrayIcon
)

from auth_dialog import authenticate_user
from database import create_database
from main import AppGuard
from watcher import ProcessWatcher


def make_icon():
    """A small rounded square drawn in code, so no image file is needed."""

    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#2563EB"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.end()

    return QIcon(pixmap)


class TrayController:

    def __init__(self, app):

        self.app = app
        self.login_window = None

        create_database()

        self.watcher = ProcessWatcher()
        self.watcher.suspicious_launch.connect(self._on_suspicious_launch)
        self.watcher.start()

        self.tray_icon = QSystemTrayIcon(make_icon())
        self.tray_icon.setToolTip("AppGuard - protection active")

        menu = QMenu()

        open_action = QAction("Open AppGuard", menu)
        open_action.triggered.connect(self.open_dashboard)
        menu.addAction(open_action)

        menu.addSeparator()

        exit_action = QAction("Exit AppGuard", menu)
        exit_action.triggered.connect(self.exit_app)
        menu.addAction(exit_action)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason):

        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_dashboard()

    def open_dashboard(self):

        existing = self._visible_window()

        if existing is not None:
            existing.raise_()
            existing.activateWindow()
            return

        self.login_window = AppGuard(watcher=self.watcher)
        self.login_window.show()

    def _visible_window(self):

        if self.login_window is None:
            return None

        dashboard = self.login_window.dashboard

        if dashboard is not None and dashboard.isVisible():
            return dashboard

        if self.login_window.isVisible():
            return self.login_window

        return None

    def _on_suspicious_launch(self, proc, app_name):

        allowed = authenticate_user(
            None,
            f"'{app_name}' was opened outside AppGuard.\n"
            "Enter your master password to allow it to run."
        )

        try:
            if allowed:
                proc.resume()
            else:
                proc.kill()

        except psutil.NoSuchProcess:
            pass

    def exit_app(self):

        self.watcher.stop()
        self.tray_icon.hide()
        self.app.quit()


def main():

    app = QApplication(sys.argv)

    # Keep running (and keep protecting) after the dashboard is closed.
    app.setQuitOnLastWindowClosed(False)

    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.critical(
            None,
            "AppGuard",
            "No system tray was found, so AppGuard cannot run in the "
            "background. Protection will not be available."
        )

    controller = TrayController(app)
    controller.open_dashboard()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
