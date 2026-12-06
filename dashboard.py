from pathlib import Path

import psutil
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget
)

PROTECTION_TOOLTIP = (
    "AppGuard asks for your master password when you launch this app "
    "from here. It does not stop the app being opened from Explorer "
    "or the Start menu."
)


import store_apps
from app_launcher import launch_application, launch_store_app
from app_manager import (
    add_app,
    add_store_app,
    check_app_status,
    load_apps,
    remove_app
)
from auth_dialog import authenticate_user
from lock_manager import is_protected, toggle_protection
from settings_manager import get_theme
from settings_dialog import SettingsDialog
from store_app_dialog import choose_store_app
from theme import (
    STATUS_BAD_COLOR,
    STATUS_GOOD_COLOR,
    build_stylesheet
)

class Dashboard(QWidget):

    def __init__(self, watcher=None):
        super().__init__()

        self.watcher = watcher

        self.setWindowTitle("AppGuard Dashboard")
        self.setMinimumSize(950, 700)

        self.current_theme = get_theme()

        self.setup_ui()
        self.apply_theme()

    # =================================
    # MAIN USER INTERFACE
    # =================================

    def setup_ui(self):

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        self.content_widget = QWidget()

        main_layout = QVBoxLayout(self.content_widget)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(20)

        self.scroll_area.setWidget(self.content_widget)
        outer_layout.addWidget(self.scroll_area)

        # HEADER
        header_layout = QHBoxLayout()
        title_layout = QVBoxLayout()

        self.title_label = QLabel("APPGUARD")
        self.title_label.setStyleSheet(
            "font-size: 28px; font-weight: bold;"
        )

        subtitle_text = "Application Management Dashboard"

        if self.watcher is not None:
            subtitle_text += "   •   Background protection is running"

        self.subtitle_label = QLabel(subtitle_text)

        title_layout.addWidget(self.title_label)
        title_layout.addWidget(self.subtitle_label)

        header_layout.addLayout(title_layout)
        header_layout.addStretch()

        self.settings_button = QPushButton("⚙ Settings")
        self.settings_button.setMinimumHeight(40)
        self.settings_button.clicked.connect(self.open_settings)

        header_layout.addWidget(self.settings_button)
        main_layout.addLayout(header_layout)

        # STATISTICS
        self.stats_frame = QFrame()
        self.stats_frame.setObjectName("card")

        stats_layout = QVBoxLayout(self.stats_frame)

        self.stats_label = QLabel()
        self.stats_label.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        stats_layout.addWidget(self.stats_label)
        main_layout.addWidget(self.stats_frame)

        # APPLICATION CONTROLS
        controls_layout = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search applications..."
        )
        self.search_input.setMinimumHeight(42)
        self.search_input.textChanged.connect(
            self.filter_applications
        )

        controls_layout.addWidget(self.search_input)

        self.add_button = QPushButton("+ Add Application")
        self.add_button.setMinimumHeight(42)
        self.add_button.clicked.connect(self.choose_application)

        controls_layout.addWidget(self.add_button)

        self.add_store_button = QPushButton("+ Add Store App")
        self.add_store_button.setMinimumHeight(42)
        self.add_store_button.clicked.connect(self.choose_store_application)

        controls_layout.addWidget(self.add_store_button)
        main_layout.addLayout(controls_layout)

        # APPLICATION TABLE
        self.app_table = QTableWidget()
        self.app_table.setColumnCount(5)
        self.app_table.setMinimumHeight(320)

        self.app_table.setHorizontalHeaderLabels([
            "Application",
            "File Path",
            "Availability",
            "Protection",
            "Action"
        ])

        header = self.app_table.horizontalHeader()

        header.setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        header.setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(
            3, QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(
            4, QHeaderView.ResizeMode.Fixed
        )

        self.app_table.setColumnWidth(4, 320)

        self.app_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.app_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.app_table.setAlternatingRowColors(True)
        self.app_table.verticalHeader().setVisible(False)

        main_layout.addWidget(self.app_table)

        # FOOTER
        self.footer_label = QLabel("AppGuard | Application Manager")
        self.footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addWidget(self.footer_label)

        self.refresh_applications()

    # =================================
    # THEME MANAGEMENT
    # =================================

    def apply_theme(self):
        self.setStyleSheet(build_stylesheet(self.current_theme))

    def _set_theme(self, theme):
        """Called by the Settings dialog the moment the theme changes."""

        self.current_theme = theme
        self.apply_theme()

    # =================================
    # SETTINGS
    # =================================

    def open_settings(self):

        dialog = SettingsDialog(self, on_theme_changed=self._set_theme)
        dialog.exec()

    # =================================
    # AUTHENTICATION HELPER
    # =================================

    def require_password(self, path, reason):
        """True if *path* is unprotected or the user proves who they are."""

        if not is_protected(path):
            return True

        return authenticate_user(self, reason)

    # =================================
    # ADD APPLICATION
    # =================================

    def choose_application(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Application",
            "",
            "Windows Applications (*.exe)"
        )

        if not file_path:
            return

        success, message = add_app(Path(file_path).stem, file_path)

        if success:
            QMessageBox.information(self, "Success", message)
            self.refresh_applications()

        else:
            QMessageBox.warning(
                self,
                "Unable to Add Application",
                message
            )

    def choose_store_application(self):

        result = choose_store_app(self)

        if result is None:
            return

        name, app_id = result

        resolved_path, error = store_apps.resolve_executable(app_id)

        if resolved_path is None:
            QMessageBox.warning(
                self,
                "Couldn't Add This App",
                "AppGuard could not find a protectable file for this "
                f"app.\n\n{error}"
            )
            return

        success, message = add_store_app(name, app_id, resolved_path)

        if success:
            QMessageBox.information(self, "Success", message)
            self.refresh_applications()

        else:
            QMessageBox.warning(
                self,
                "Unable to Add Application",
                message
            )

    # =================================
    # TABLE
    # =================================

    def refresh_applications(self):

        apps = load_apps()

        self.app_table.setRowCount(0)

        available_apps = 0
        protected_apps = 0

        for app in apps:

            name = app["name"]
            path = app["path"]
            app_id = app.get("app_id")
            is_store_app = app_id is not None

            # A Store app's file sits in a system-protected folder
            # AppGuard may not be able to stat reliably, and it isn't
            # launched by running that file directly anyway, so
            # availability is judged differently for these.
            if is_store_app:
                status = "Store App"
                available = True
            else:
                status = check_app_status(path)
                available = status == "Available"

            protected = is_protected(path)

            if available:
                available_apps += 1

            if protected:
                protected_apps += 1

            row = self.app_table.rowCount()
            self.app_table.insertRow(row)

            status_item = QTableWidgetItem(status)
            status_item.setForeground(QBrush(QColor(
                STATUS_BAD_COLOR
                if status == "Missing"
                else STATUS_GOOD_COLOR
            )))

            protection_item = QTableWidgetItem(
                "Protected (setting)" if protected else "Unprotected"
            )
            protection_item.setToolTip(PROTECTION_TOOLTIP)

            self.app_table.setItem(row, 0, QTableWidgetItem(name))
            self.app_table.setItem(row, 1, QTableWidgetItem(path))
            self.app_table.setItem(row, 2, status_item)
            self.app_table.setItem(row, 3, protection_item)

            self.app_table.setCellWidget(
                row,
                4,
                self.make_action_cell(
                    name,
                    path,
                    available,
                    protected,
                    app_id
                )
            )

            self.app_table.setRowHeight(row, 44)

        total_apps = len(apps)

        self.stats_label.setText(
            f"Applications: {total_apps}    |    "
            f"Available: {available_apps}    |    "
            f"Missing: {total_apps - available_apps}    |    "
            f"Marked Protected: {protected_apps}"
        )

        self.filter_applications(self.search_input.text())

    def make_action_cell(self, name, path, available, protected, app_id=None):
        """Build the Launch / Protect / Remove buttons for one row."""

        launch_button = QPushButton("Launch")
        launch_button.setFixedSize(85, 36)
        launch_button.setEnabled(available)
        launch_button.clicked.connect(
            lambda checked=False, p=path, a=app_id:
            self.launch_selected_application(p, a)
        )

        protection_button = QPushButton(
            "Unprotect" if protected else "Protect"
        )
        protection_button.setFixedSize(100, 36)
        protection_button.clicked.connect(
            lambda checked=False, p=path:
            self.change_protection(p)
        )

        remove_button = QPushButton("Remove")
        remove_button.setFixedSize(85, 36)
        remove_button.setProperty("danger", True)
        remove_button.clicked.connect(
            lambda checked=False, n=name, p=path:
            self.remove_application(n, p)
        )

        cell = QWidget()
        cell.setObjectName("actionCell")

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(5, 4, 5, 4)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(launch_button)
        layout.addWidget(protection_button)
        layout.addWidget(remove_button)

        return cell

    # =================================
    # ROW ACTIONS
    # =================================

    def change_protection(self, path):

        # Turning protection OFF must prove you know the password,
        # otherwise anyone at an unlocked dashboard could disable it.
        if not self.require_password(
            path,
            "Enter your master password to remove protection."
        ):
            return

        toggle_protection(path)
        self.refresh_applications()

    def launch_selected_application(self, path, app_id=None):

        if not self.require_password(
            path,
            "Enter your master password to launch this application."
        ):
            return

        if app_id is not None:
            self._launch_store_app(path, app_id)
        else:
            self._launch_regular_app(path)

    def _launch_regular_app(self, path):

        success, message, process = launch_application(path)

        if not success:
            QMessageBox.warning(self, "Launch Failed", message)
            return

        # Tell the watcher this launch came from AppGuard, so it does
        # not immediately challenge the very app we just unlocked.
        if self.watcher is not None and process is not None:

            try:
                create_time = psutil.Process(process.pid).create_time()

            except psutil.Error:
                create_time = None

            if create_time is not None:
                self.watcher.trust(process.pid, create_time)

    def _launch_store_app(self, path, app_id):

        success, message = launch_store_app(app_id)

        if not success:
            QMessageBox.warning(self, "Launch Failed", message)
            return

        # Store apps are activated through Windows itself, so there is
        # no pid to hand to the watcher - trust the path for a short
        # window instead. See ProcessWatcher.trust_path_for().
        if self.watcher is not None:
            self.watcher.trust_path_for(path)

    def remove_application(self, name, path):

        if not self.require_password(
            path,
            "Enter your master password to remove this application."
        ):
            return

        answer = QMessageBox.question(
            self,
            "Remove Application",
            f"Remove '{name}' from AppGuard?\n\n"
            "The program itself will not be deleted.",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            remove_app(path)
            self.refresh_applications()

    # =================================
    # SEARCH
    # =================================

    def filter_applications(self, search_text):

        search_text = search_text.lower().strip()

        for row in range(self.app_table.rowCount()):

            name = self.app_table.item(row, 0).text().lower()
            path = self.app_table.item(row, 1).text().lower()

            matches = search_text in name or search_text in path

            self.app_table.setRowHidden(row, not matches)
