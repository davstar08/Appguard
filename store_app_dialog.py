"""Dialog for picking an app installed through the Microsoft Store."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout
)

import store_apps


ICON_SIZE = 36


def _fallback_icon(name):
    """A simple drawn circle with the app's first letter.

    Used whenever a real logo couldn't be found or Qt couldn't load
    it, so the list never shows a blank space.
    """

    letter = (name.strip()[:1] or "?").upper()

    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#374151"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(2, 2, 60, 60)

    painter.setPen(QColor("#F9FAFB"))
    font = painter.font()
    font.setPointSize(26)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(
        pixmap.rect(), Qt.AlignmentFlag.AlignCenter, letter
    )
    painter.end()

    return QIcon(pixmap)


def _load_icon(logo_path, name):
    """The app's real icon if it can be loaded, otherwise a fallback."""

    if logo_path:

        icon = QIcon(logo_path)

        if not icon.isNull():
            return icon

    return _fallback_icon(name)


class StoreAppDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Add a Microsoft Store App")
        self.resize(480, 420)

        self.selected = None  # (name, app_id) once something is chosen

        layout = QVBoxLayout(self)

        info = QLabel(
            "Apps installed through the Microsoft Store. "
            "Select one and choose Add Selected."
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        self.list_widget = QListWidget()
        self.list_widget.setIconSize(QSize(ICON_SIZE, ICON_SIZE))
        layout.addWidget(self.list_widget)

        buttons = QHBoxLayout()

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.load_apps)

        self.add_button = QPushButton("Add Selected")
        self.add_button.clicked.connect(self.accept_selection)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)

        buttons.addWidget(self.refresh_button)
        buttons.addStretch()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.cancel_button)

        layout.addLayout(buttons)

        self.load_apps()

    def load_apps(self):

        self.list_widget.clear()
        self.list_widget.addItem("Loading...")

        # Reading icons out of every package's manifest can take a
        # few seconds; let that placeholder actually paint first.
        QApplication.processEvents()

        apps = store_apps.list_store_apps()

        self.list_widget.clear()

        if not apps:
            self.list_widget.addItem(
                "No Microsoft Store apps were found."
            )
            return

        for app in apps:

            item = QListWidgetItem(
                _load_icon(app.get("logo"), app["name"]),
                app["name"]
            )
            item.setSizeHint(QSize(-1, ICON_SIZE + 16))
            item.setData(Qt.ItemDataRole.UserRole, app)

            self.list_widget.addItem(item)

    def accept_selection(self):

        item = self.list_widget.currentItem()

        if item is None or item.data(Qt.ItemDataRole.UserRole) is None:

            QMessageBox.information(
                self,
                "Select an App",
                "Choose an app from the list first."
            )
            return

        app = item.data(Qt.ItemDataRole.UserRole)
        self.selected = (app["name"], app["app_id"])

        self.accept()


def choose_store_app(parent=None):
    """Show the dialog. Returns (name, app_id), or None if cancelled."""

    dialog = StoreAppDialog(parent)

    if dialog.exec() == QDialog.DialogCode.Accepted:
        return dialog.selected

    return None
