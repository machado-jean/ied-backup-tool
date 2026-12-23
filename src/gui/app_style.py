"""Visual style shared by every window, on top of the base theme.

Widgets opt into variations with the ``role`` property, such as "primary" or "ghost".
"""

from __future__ import annotations

from typing import Literal

from src.core.project_status import StatusLevel
from src.gui.resources import check_icon_path, chevron_icon_path

ThemeName = Literal["light", "dark"]

APP_COLORS: dict[ThemeName, dict[str, str]] = {
    "light": {
        "surface": "#ffffff",
        "text": "#1f2328",
        "muted": "#59636e",
        "line": "#e2e7ec",
        "border": "#d0d7de",
        "hover": "#e7ecf1",
        "selected": "#e1eefd",
        "accent": "#0860c4",
        "primary": "#0969da",
        "primary_hover": "#0757b5",
        "primary_text": "#ffffff",
        "danger": "#c01c28",
        "danger_hover": "#fbe3e4",
        "disabled": "#8c959f",
        "control": "#7d8792",
    },
    "dark": {
        "surface": "#181b1f",
        "text": "#e6e9ed",
        "muted": "#9aa4b0",
        "line": "#2a2f36",
        "border": "#3a414a",
        "hover": "#2e343c",
        "selected": "#1f3450",
        "accent": "#77b7ff",
        "primary": "#2f6fd0",
        "primary_hover": "#2862bb",
        "primary_text": "#ffffff",
        "danger": "#ff8a82",
        "danger_hover": "#3d2527",
        "disabled": "#6b7480",
        "control": "#7d8792",
    },
}
# ``None`` is a status that is still being checked.
STATUS_COLORS: dict[ThemeName, dict[StatusLevel | None, str]] = {
    "light": {
        None: "#8b949e",
        StatusLevel.OK: "#1a7f37",
        StatusLevel.PENDING: "#bf8700",
        StatusLevel.ATU_NEWER: "#0969da",
        StatusLevel.ERROR: "#cf222e",
    },
    "dark": {
        None: "#7d8590",
        StatusLevel.OK: "#3fb950",
        StatusLevel.PENDING: "#e3b341",
        StatusLevel.ATU_NEWER: "#58a6ff",
        StatusLevel.ERROR: "#f85149",
    },
}


def app_style_sheet(theme: ThemeName) -> str:
    """Return the shared style with the colors of one theme."""

    return _TEMPLATE.format(
        check=check_icon_path().as_posix(),
        chevron=chevron_icon_path().as_posix(),
        chevron_up=chevron_icon_path(up=True).as_posix(),
        **APP_COLORS[theme],
    )


_TEMPLATE = """
QLabel[role="title"] {{ font-size: 22px; font-weight: 600; }}
QLabel[role="name"] {{ font-size: 15px; font-weight: 600; }}
QLabel[role="muted"] {{ color: {muted}; }}
QLabel[role="empty"] {{
    color: {muted};
    padding: 24px;
}}
QLabel[role="metric"] {{ font-size: 20px; font-weight: 600; }}
QLabel[role="metric"][zero="true"] {{ color: {disabled}; }}
QGroupBox {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 8px;
    margin-top: 0;
    padding: 34px 6px 6px 6px;
}}
QGroupBox::title {{
    color: {muted};
    subcontrol-origin: border;
    subcontrol-position: top left;
    left: 14px;
    top: 10px;
    padding: 0;
}}
QPlainTextEdit, QListWidget {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 8px;
    padding: 6px;
}}
QPlainTextEdit {{ color: {muted}; }}
QPlainTextEdit[role="embedded"] {{
    background-color: transparent;
    border: none;
    padding: 0;
}}
QComboBox, QSpinBox {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 6px;
    min-height: 32px;
}}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: url("{chevron}"); width: 16px; height: 16px; }}
QComboBox QAbstractItemView {{ background-color: {surface}; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator, QListView::indicator {{
    width: 16px;
    height: 16px;
    background-color: {surface};
    border: 1px solid {control};
    border-radius: 4px;
}}
QCheckBox::indicator:hover, QCheckBox::indicator:focus, QListView::indicator:hover {{
    border-color: {accent};
}}
QCheckBox::indicator:checked, QListView::indicator:checked {{
    background-color: {primary};
    border-color: {primary};
    image: url("{check}");
}}
QCheckBox::indicator:disabled {{ border-color: {border}; background-color: {hover}; }}
QCheckBox::indicator:checked:disabled {{
    border-color: {disabled};
    background-color: {disabled};
}}
QMenu {{ background-color: {surface}; border: 1px solid {border}; padding: 4px; }}
QMenu::item {{ padding: 7px 18px; border-radius: 4px; }}
QMenu::item:selected {{ color: {text}; background-color: {hover}; }}
QLineEdit {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 0 10px;
    min-height: 32px;
}}
QLineEdit[role="compact"] {{ padding: 0 6px; min-height: 24px; }}
QSpinBox::up-button, QSpinBox::down-button {{ background-color: transparent; border: none; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background-color: {hover}; }}
QSpinBox::up-arrow {{ image: url("{chevron_up}"); width: 12px; height: 12px; }}
QSpinBox::down-arrow {{ image: url("{chevron}"); width: 12px; height: 12px; }}
QSpinBox QLineEdit {{ border: none; padding: 0; min-height: 0; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus {{
    border-color: {accent};
}}
QPushButton {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 0 14px;
    min-height: 32px;
}}
QPushButton:hover {{ background-color: {hover}; border-color: {border}; }}
QPushButton:focus {{ border-color: {accent}; }}
QPushButton:disabled {{ color: {disabled}; background-color: transparent; }}
QPushButton[role="menu"] {{ padding-right: 30px; }}
QPushButton::menu-indicator {{
    image: url("{chevron}");
    width: 16px;
    height: 16px;
    subcontrol-origin: padding;
    subcontrol-position: center right;
    right: 10px;
}}
QPushButton[role="primary"] {{
    color: {primary_text};
    background-color: {primary};
    border-color: {primary};
    font-weight: 600;
    padding: 0 24px;
}}
QPushButton[role="primary"]:hover {{ background-color: {primary_hover}; }}
QPushButton[role="primary"]:focus {{ border-color: {text}; }}
QPushButton[role="primary"]:disabled {{
    color: {disabled};
    background-color: {hover};
    border-color: {hover};
}}
QPushButton[role="ghost"], QPushButton[role="danger"], QPushButton[role="chip"] {{
    background-color: transparent;
    border-color: transparent;
}}
QPushButton[role="ghost"]:hover, QPushButton[role="chip"]:hover {{
    background-color: {hover};
}}
QPushButton[role="icon"] {{
    background-color: transparent;
    border-color: transparent;
    padding: 0;
    min-height: 0;
}}
QPushButton[role="icon"]:hover {{ background-color: {hover}; }}
QPushButton[role="danger"] {{ color: {danger}; }}
QPushButton[role="danger"]:hover {{ background-color: {danger_hover}; }}
QPushButton[role="danger"]:disabled {{ color: {disabled}; }}
QPushButton[role="chip"] {{
    color: {muted};
    border-radius: 14px;
    padding: 0 12px;
    min-height: 26px;
}}
QPushButton[role="chip"]:checked {{
    color: {text};
    background-color: {surface};
    border-color: {border};
    font-weight: 600;
}}
QPushButton[role="ghost"]:focus, QPushButton[role="danger"]:focus,
QPushButton[role="icon"]:focus, QPushButton[role="chip"]:focus {{
    border-color: {accent};
}}
QPushButton[role="shortcut"] {{
    color: {accent};
    background-color: transparent;
    border: none;
    border-radius: 5px;
    padding: 0 10px;
    min-height: 26px;
}}
QPushButton[role="shortcut"]:hover {{ background-color: {hover}; }}
QPushButton[role="shortcut"]:disabled {{ color: {disabled}; }}
QTableView {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 8px;
    outline: 0;
    selection-color: {text};
    selection-background-color: {selected};
}}
QTableView[role="embedded"] {{ background-color: transparent; border: none; border-radius: 0; }}
QTableView::item {{
    border: none;
    border-bottom: 1px solid {line};
    padding: 0 8px;
}}
QTableView::item:selected {{ color: {text}; background-color: {selected}; }}
QHeaderView {{ background-color: transparent; border: none; }}
QHeaderView::section {{
    color: {muted};
    background-color: transparent;
    border: none;
    border-bottom: 1px solid {border};
    padding: 9px 11px;
}}
QFrame[role="card"] {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 8px;
}}
"""
