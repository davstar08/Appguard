"""AppGuard's Settings dialog - theme, startup, and account options."""

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout
)

import startup_manager
from database import save_password
from security import check_login, hash_password, validate_new_password
from settings_manager import get_theme, save_theme


def _section_label(text):

    label = QLabel(text)
    label.setStyleSheet("font-size: 15px; font-weight: bold;")

    return label


def _divider():

    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)

    return line


class SettingsDialog(QDialog):

    def __init__(self, parent=None, on_theme_changed=None):
        super().__init__(parent)

        # Called with the new theme name ("dark"/"light") the moment
        # it changes, so the dashboard behind this dialog can update
        # immediately instead of waiting until Settings is closed.
        self.on_theme_changed = on_theme_changed

        self.setWindowTitle("AppGuard Settings")
        self.resize(420, 320)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # ---- Appearance ----
        layout.addWidget(_section_label("Appearance"))

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Theme:"))

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])
        self.theme_combo.setCurrentText(get_theme().capitalize())
        self.theme_combo.currentTextChanged.connect(self._theme_changed)

        theme_row.addWidget(self.theme_combo)
        theme_row.addStretch()
        layout.addLayout(theme_row)

        layout.addWidget(_divider())

        # ---- Startup ----
        layout.addWidget(_section_label("Startup"))

        self.startup_button = QPushButton()
        self.startup_button.clicked.connect(self._toggle_startup)
        self._update_startup_button()

        layout.addWidget(self.startup_button)

        layout.addWidget(_divider())

        # ---- Security ----
        layout.addWidget(_section_label("Security"))

        change_password_button = QPushButton("Change Master Password")
        change_password_button.clicked.connect(self._change_password)
        layout.addWidget(change_password_button)

        layout.addStretch()

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        layout.addWidget(close_button)

    # ---- Appearance ----

    def _theme_changed(self, text):

        theme = text.lower()
        save_theme(theme)

        if self.on_theme_changed:
            self.on_theme_changed(theme)

    # ---- Startup ----

    def _update_startup_button(self):

        if startup_manager.is_enabled():
            self.startup_button.setText(
                "✓ Starts automatically with Windows (click to turn off)"
            )
        else:
            self.startup_button.setText(
                "Start AppGuard automatically with Windows"
            )

    def _toggle_startup(self):

        if startup_manager.is_enabled():
            success, message = startup_manager.disable_start_with_windows()
        else:
            success, message = startup_manager.enable_start_with_windows()

        if not success:
            QMessageBox.warning(self, "Startup Setting", message)

        self._update_startup_button()

    # ---- Security ----

    def _change_password(self):

        dialog = ChangePasswordDialog(self)
        dialog.exec()


class ChangePasswordDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Change Master Password")
        self.setFixedSize(360, 280)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        self.current_input = QLineEdit()
        self.current_input.setPlaceholderText("Current password")
        self.current_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.new_input = QLineEdit()
        self.new_input.setPlaceholderText("New password")
        self.new_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("Confirm new password")
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)

        for field in (
            self.current_input, self.new_input, self.confirm_input
        ):
            field.setMinimumHeight(38)
            field.returnPressed.connect(self._save)
            layout.addWidget(field)

        save_button = QPushButton("Change Password")
        save_button.clicked.connect(self._save)
        layout.addWidget(save_button)

        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        layout.addWidget(cancel_button)

        self.current_input.setFocus()

    def _save(self):

        current = self.current_input.text()
        new_password = self.new_input.text()
        confirm = self.confirm_input.text()

        if not current:
            QMessageBox.warning(
                self, "Missing Password", "Enter your current password."
            )
            return

        success, message = check_login(current)

        if not success:
            QMessageBox.warning(self, "Incorrect Password", message)
            self.current_input.clear()
            self.current_input.setFocus()
            return

        problem = validate_new_password(new_password, confirm)

        if problem:
            QMessageBox.warning(self, "Invalid Password", problem)
            return

        save_password(hash_password(new_password))

        QMessageBox.information(
            self, "Success", "Your master password has been changed."
        )

        self.accept()
