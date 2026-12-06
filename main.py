"""AppGuard - login window and program entry point."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget
)

from dashboard import Dashboard
from database import (
    create_database,
    get_password_hash,
    save_password
)
from security import (
    check_login,
    hash_password,
    validate_new_password
)
from settings_manager import get_theme
from theme import build_stylesheet


class AppGuard(QMainWindow):

    def __init__(self, watcher=None):
        super().__init__()

        # The ProcessWatcher started by tray.py, so the dashboard can
        # tell it to trust apps launched through the Launch button.
        # None when main.py is run on its own, without the tray app.
        self.watcher = watcher

        self.dashboard = None
        self.is_setup = False
        self.stored_hash = None

        create_database()

        self.setWindowTitle("AppGuard")
        self.setFixedSize(500, 550)

        self.create_interface()

        # The login window now follows the saved theme instead of
        # always starting in dark mode.
        self.setStyleSheet(build_stylesheet(get_theme()))

    def create_interface(self):

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(55, 40, 55, 40)
        layout.setSpacing(15)

        self.logo = QLabel("APPGUARD")
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo.setStyleSheet(
            "font-size: 30px; font-weight: bold;"
        )
        layout.addWidget(self.logo)

        self.heading = QLabel()
        self.heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.heading.setStyleSheet(
            "font-size: 23px; font-weight: bold;"
        )
        layout.addWidget(self.heading)

        self.description = QLabel()
        self.description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.description.setWordWrap(True)
        layout.addWidget(self.description)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Master password")
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password_input.setMinimumHeight(45)
        layout.addWidget(self.password_input)

        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText(
            "Confirm master password"
        )
        self.confirm_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.confirm_input.setMinimumHeight(45)
        layout.addWidget(self.confirm_input)

        self.action_button = QPushButton()
        self.action_button.setMinimumHeight(48)
        layout.addWidget(self.action_button)

        layout.addStretch()

        self.action_button.clicked.connect(self.authenticate)
        self.password_input.returnPressed.connect(self.authenticate)
        self.confirm_input.returnPressed.connect(self.authenticate)

        self.set_mode()

    def set_mode(self):
        """Show the 'create password' or the 'unlock' version of the window."""

        self.stored_hash = get_password_hash()

        if self.stored_hash is None:

            self.is_setup = True

            self.heading.setText("Create Master Password")
            self.description.setText(
                "Set a password to secure your AppGuard account."
            )
            self.confirm_input.show()
            self.action_button.setText("Create Password")

        else:

            self.is_setup = False

            self.heading.setText("Welcome Back")
            self.description.setText(
                "Enter your master password to continue."
            )
            self.confirm_input.hide()
            self.action_button.setText("Unlock AppGuard")

    def authenticate(self):

        password = self.password_input.text()

        if not password:
            QMessageBox.warning(
                self,
                "Missing Password",
                "Please enter your password."
            )
            return

        try:

            if self.is_setup:
                self.create_master_password(password)

            else:
                self.unlock(password)

        except Exception as error:

            QMessageBox.critical(
                self,
                "AppGuard Error",
                f"An unexpected error occurred:\n{error}"
            )

    def create_master_password(self, password):

        problem = validate_new_password(
            password,
            self.confirm_input.text()
        )

        if problem:
            # Keep what the user typed so they can fix it.
            QMessageBox.warning(self, "Invalid Password", problem)
            return

        save_password(hash_password(password))

        QMessageBox.information(
            self,
            "Success",
            "Master password created successfully!"
        )

        self.open_dashboard()

    def unlock(self, password):

        success, message = check_login(password)

        if success:
            self.open_dashboard()
            return

        QMessageBox.warning(self, "Access Denied", message)

        self.password_input.clear()
        self.password_input.setFocus()

    def open_dashboard(self):

        # Never leave passwords sitting in the widgets.
        self.password_input.clear()
        self.confirm_input.clear()

        self.dashboard = Dashboard(watcher=self.watcher)
        self.dashboard.show()

        self.close()


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = AppGuard()
    window.show()

    sys.exit(app.exec())
