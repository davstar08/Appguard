"""Password prompt shown before a protected action."""

from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout
)

from security import check_login


class AuthenticationDialog(QDialog):

    def __init__(self, parent=None, reason=None):
        super().__init__(parent)

        self.setWindowTitle("AppGuard Authentication")
        self.setFixedSize(380, 230)
        self.setModal(True)

        self.authenticated = False

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        title = QLabel("Application Protected")
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        instruction = QLabel(
            reason or
            "Enter your AppGuard master password to continue."
        )
        instruction.setWordWrap(True)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText(
            "Enter master password"
        )
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )
        self.password_input.returnPressed.connect(
            self.check_password
        )

        self.login_button = QPushButton("Continue")
        self.login_button.clicked.connect(
            self.check_password
        )

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(
            self.reject
        )

        layout.addWidget(title)
        layout.addWidget(instruction)
        layout.addWidget(self.password_input)
        layout.addWidget(self.login_button)
        layout.addWidget(self.cancel_button)

        self.password_input.setFocus()

    def check_password(self):

        password = self.password_input.text()

        if not password:
            QMessageBox.warning(
                self,
                "Password Required",
                "Please enter your master password."
            )
            return

        success, message = check_login(password)

        if success:
            self.authenticated = True
            self.accept()
            return

        QMessageBox.warning(
            self,
            "Authentication Failed",
            message
        )

        self.password_input.clear()
        self.password_input.setFocus()


def authenticate_user(parent=None, reason=None):
    """Show the dialog. Returns True only if the password was correct."""

    dialog = AuthenticationDialog(parent, reason)

    return dialog.exec() == QDialog.DialogCode.Accepted
