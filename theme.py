"""One place for AppGuard's colours and Qt stylesheet.

Both the login window and the dashboard use build_stylesheet(), so the
two can no longer drift apart.
"""

from string import Template


PALETTES = {
    "dark": {
        "window": "#111827",
        "surface": "#1F2937",
        "surface_alt": "#263244",
        "border": "#374151",
        "text": "#F9FAFB",
        "input_bg": "#1F2937",
        "header_bg": "#374151",
        "header_text": "#FFFFFF",
        "disabled_bg": "#4B5563",
        "disabled_text": "#D1D5DB",
    },
    "light": {
        "window": "#F3F4F6",
        "surface": "#FFFFFF",
        "surface_alt": "#F9FAFB",
        "border": "#D1D5DB",
        "text": "#111827",
        "input_bg": "#FFFFFF",
        "header_bg": "#E5E7EB",
        "header_text": "#111827",
        "disabled_bg": "#9CA3AF",
        "disabled_text": "#FFFFFF",
    },
}

# Colours that are the same in both themes.
STATUS_BAD_COLOR = "#EF4444"
STATUS_GOOD_COLOR = "#10B981"


_TEMPLATE = Template("""
    QWidget {
        background-color: $window;
        color: $text;
        font-size: 13px;
    }

    QLabel {
        background: transparent;
        color: $text;
    }

    QFrame#card {
        background-color: $surface;
        border-radius: 10px;
    }

    QWidget#actionCell {
        background: transparent;
    }

    QPushButton {
        background-color: #2563EB;
        color: white;
        border: none;
        border-radius: 7px;
        padding: 10px;
        font-weight: bold;
    }

    QPushButton:hover {
        background-color: #1D4ED8;
    }

    QPushButton[danger="true"] {
        background-color: #DC2626;
    }

    QPushButton[danger="true"]:hover {
        background-color: #B91C1C;
    }

    QPushButton:disabled {
        background-color: $disabled_bg;
        color: $disabled_text;
    }

    QLineEdit {
        background-color: $input_bg;
        color: $text;
        border: 1px solid $border;
        border-radius: 8px;
        padding: 10px;
    }

    QTableWidget {
        background-color: $surface;
        alternate-background-color: $surface_alt;
        color: $text;
        border: 1px solid $border;
        gridline-color: $border;
        border-radius: 7px;
    }

    QHeaderView::section {
        background-color: $header_bg;
        color: $header_text;
        padding: 10px;
        border: none;
        font-weight: bold;
    }
""")


def build_stylesheet(theme):
    """Return the stylesheet for "dark" or "light" (dark if unknown)."""

    palette = PALETTES.get(theme, PALETTES["dark"])

    return _TEMPLATE.substitute(palette)
