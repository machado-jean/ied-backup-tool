"""Dialogs that let the user choose among found folders or files."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.i18n import ui_text


class PathChoiceDialog(QDialog):
    """List paths with a checkbox and one action for the checked ones."""

    title_key = ""
    message_key = ""
    action_key = ""
    action_role = "primary"
    initially_checked = True

    def __init__(
        self, paths: tuple[Path, ...], *, language: str, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(ui_text(self.title_key, language))
        self.setMinimumSize(720, 420)
        layout = QVBoxLayout(self)
        message = QLabel(ui_text(self.message_key, language).format(count=len(paths)))
        message.setWordWrap(True)
        layout.addWidget(message)
        self.list = QListWidget()
        self.list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        # Without scrolling, long paths are shortened in the middle and keep their end.
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for path in paths:
            item = QListWidgetItem(self._item_text(path))
            item.setToolTip(str(path))
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if self.initially_checked else Qt.CheckState.Unchecked
            )
            self.list.addItem(item)
        self.list.itemChanged.connect(self._update_button)
        layout.addWidget(self.list, 1)
        buttons = QHBoxLayout()
        for key, state in (
            ("select_all", Qt.CheckState.Checked),
            ("select_none", Qt.CheckState.Unchecked),
        ):
            button = QPushButton(ui_text(key, language))
            button.setAutoDefault(False)
            button.clicked.connect(lambda _=False, value=state: self._set_all(value))
            buttons.addWidget(button)
        buttons.addStretch()
        self.action_button = QPushButton(ui_text(self.action_key, language))
        self.action_button.setProperty("role", self.action_role)
        self.action_button.clicked.connect(self.accept)
        cancel_button = QPushButton(ui_text("cancel", language))
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(self.action_button)
        buttons.addWidget(cancel_button)
        layout.addLayout(buttons)
        # Enter must not run an action that is not safe by default.
        (self.action_button if self.initially_checked else cancel_button).setDefault(True)
        self._update_button()

    def _item_text(self, path: Path) -> str:
        return str(path)

    def _items(self) -> list[QListWidgetItem]:
        return [self.list.item(row) for row in range(self.list.count())]

    def _set_all(self, state: Qt.CheckState) -> None:
        for item in self._items():
            item.setCheckState(state)

    def _update_button(self) -> None:
        self.action_button.setEnabled(bool(self.selected_paths()))

    def selected_paths(self) -> tuple[Path, ...]:
        """Return the checked paths."""

        return tuple(
            item.data(Qt.ItemDataRole.UserRole)
            for item in self._items()
            if item.checkState() == Qt.CheckState.Checked
        )


class FoundProjectsDialog(PathChoiceDialog):
    """Choose the found projects to register, since old copies may appear too."""

    title_key = "project_find_existing"
    message_key = "projects_found"
    action_key = "projects_register"

    def _item_text(self, path: Path) -> str:
        return f"{path.name}  -  {path}"


class OldExecutablesDialog(PathChoiceDialog):
    """Choose old executables to recycle; nothing is checked beforehand."""

    title_key = "old_executables_title"
    message_key = "old_executables_found"
    action_key = "old_executables_recycle"
    action_role = "danger"
    initially_checked = False
