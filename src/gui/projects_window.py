"""Home window that lists the registered projects and opens one at a time."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from time import monotonic

from PySide6.QtCore import QEvent, QFile, QPoint, Qt, QThread, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.config.config_manager import ConfigError
from src.config.project_store import (
    ProjectConfigStore,
    ProjectRecord,
    ProjectStore,
    ProjectStoreError,
    read_local_config,
    timestamp_now,
)
from src.core.app_logging import get_logger
from src.core.i18n import ui_text
from src.core.local_drives import fixed_drives
from src.core.old_executables import find_old_executables
from src.core.project_status import ProjectStatus, StatusLevel
from src.gui.app_style import STATUS_COLORS
from src.gui.app_window import AppWindowMixin
from src.gui.elided_label import ElidedLabel
from src.gui.folder_search_worker import FolderSearchWorker
from src.gui.found_projects_dialog import FoundProjectsDialog, OldExecutablesDialog
from src.gui.language_button import configure_language_button
from src.gui.main_window import MainWindow
from src.gui.message_box import question_yes_no
from src.gui.project_dialog import IdentityDialog, ProjectDialog
from src.gui.project_status_checker import ProjectStatusChecker
from src.gui.resources import app_icon_path, language_flag_path
from src.gui.startup_instructions import StartupInstructionsDialog
from src.gui.status_dot import StatusDotDelegate, status_dot_icon
from src.gui.theme import (
    apply_theme,
    configure_theme_button,
    set_theme_button_state,
    sync_native_title_bar,
)
from src.version import APP_DISPLAY_NAME

DATE_FORMAT = "%d/%m/%Y %H:%M"
PROJECT_ID_ROLE = Qt.ItemDataRole.UserRole
# Column text key (ATU and HIS are not translated) and project attribute.
STATUS_COLUMN, NAME_COLUMN, BACKUP_COLUMN, SHORTCUTS_COLUMN = range(4)
SHORTCUTS = (("project_shortcut", "project_dir"), ("", "atu_path"), ("", "his_path"))
SHORTCUT_LABEL_KEYS = {"atu_path": "atu_folder", "his_path": "his_folder"}
# Columns that sort the list and the name kept in the preferences.
SORT_COLUMNS = {STATUS_COLUMN: "status", NAME_COLUMN: "name", BACKUP_COLUMN: "backup"}
SORT_ARROWS = {False: " \u25b2", True: " \u25bc"}
# What needs attention comes first, in the default order and in ascending status.
STATUS_SORT_ORDER = (
    StatusLevel.ERROR,
    StatusLevel.ATU_NEWER,
    StatusLevel.PENDING,
    StatusLevel.OK,
)
OPEN_WINDOW_OFFSET = 32
ROW_HEIGHT = 44
SHORTCUT_PADDING = 24
INACTIVE_FILTER = "inactive"
# Horizontal padding and border of the ``chip`` style, with a small margin.
CHIP_PADDING = 30
CHIP_ICON_GAP = 4
# Order and text of the filters; ``None`` shows every project.
STATUS_FILTERS = (
    (None, "filter_all"),
    (StatusLevel.OK, "filter_ok"),
    (StatusLevel.PENDING, "filter_pending"),
    (StatusLevel.ATU_NEWER, "filter_atu_newer"),
    (StatusLevel.ERROR, "filter_error"),
    (INACTIVE_FILTER, "filter_inactive"),
)
MAX_ISSUES_SHOWN = 6
# Returning to the list checks again, but not on every quick window switch.
STATUS_RECHECK_SECONDS = 5
# Another person may update a shared ATU while the list stays open.
STATUS_REFRESH_INTERVAL_MS = 2 * 60 * 1000


class ProjectsWindow(AppWindowMixin, QMainWindow):
    """Manage the central project list."""

    def __init__(self, store: ProjectStore) -> None:
        super().__init__()
        self.store = store
        self.settings = store.load_settings()
        self.language = self.settings.language
        self.logger = get_logger("projects_window")
        self.current_theme = apply_theme(QApplication.instance(), self.settings.theme)
        self.projects: dict[str, ProjectRecord] = {}
        self.statuses: dict[str, ProjectStatus] = {}
        self.status_checker = ProjectStatusChecker(self)
        self.status_checker.checked.connect(self._on_status_checked)
        self.status_checker.finished.connect(self._show_check_state)
        self.status_checker.finished.connect(self._apply_sort)
        self.last_status_check = 0.0
        self.last_check_finished: datetime | None = None
        self.status_timer = QTimer(self)
        self.status_timer.setInterval(STATUS_REFRESH_INTERVAL_MS)
        self.status_timer.timeout.connect(self._refresh_statuses_periodically)
        self.project_window: MainWindow | None = None
        self.retired_windows: list[MainWindow] = []
        self.search_thread: QThread | None = None
        self.search_worker: FolderSearchWorker | None = None
        self.search_dialog: QProgressDialog | None = None
        self._init_update_state()

        self.setWindowTitle(APP_DISPLAY_NAME)
        self.setWindowIcon(QIcon(str(app_icon_path())))
        self.setMinimumSize(760, 540)
        self.resize(940, 660)
        self._build_ui()
        self.reload_projects()
        self.table.setFocus()
        self.status_timer.start()
        self.schedule_update_check()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt API
        """Synchronize the native title bar after Windows creates the handle."""

        super().showEvent(event)
        sync_native_title_bar(self, self.current_theme)

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 14)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self.title_label = QLabel()
        self.title_label.setProperty("role", "title")
        self.identity_button = QPushButton()
        self.identity_button.clicked.connect(self.edit_identity)
        self.help_button = QPushButton()
        self.help_button.clicked.connect(self.open_help_document)
        self.theme_button = QPushButton()
        configure_theme_button(self.theme_button)
        self.theme_button.clicked.connect(self.toggle_theme)
        self.language_button = QPushButton()
        configure_language_button(self.language_button)
        self.language_button.clicked.connect(self.toggle_language)
        top.addWidget(self.title_label, 1)
        self.identity_button.setProperty("role", "ghost")
        self.help_button.setProperty("role", "ghost")
        for button in (
            self.identity_button,
            self.help_button,
            self.theme_button,
            self.language_button,
        ):
            top.addWidget(button)
        layout.addLayout(top)

        actions = QHBoxLayout()
        self.new_button = QPushButton()
        self.new_button.clicked.connect(self.create_project)
        self.find_button = QPushButton()
        search_menu = QMenu(self.find_button)
        self.search_computer_action = search_menu.addAction("")
        self.search_computer_action.triggered.connect(self.search_computer)
        self.search_folder_action = search_menu.addAction("")
        self.search_folder_action.triggered.connect(self.search_folder)
        search_menu.addSeparator()
        self.old_executables_action = search_menu.addAction("")
        self.old_executables_action.triggered.connect(self.review_old_executables)
        self.find_button.setMenu(search_menu)
        self.find_button.setProperty("role", "menu")
        self.filter_input = QLineEdit()
        self.filter_input.setClearButtonEnabled(True)
        self.filter_input.textChanged.connect(self._apply_filter)
        self.refresh_button = QPushButton()
        self.refresh_button.clicked.connect(self.check_statuses)
        actions.addWidget(self.filter_input, 1)
        actions.addWidget(self.refresh_button)
        actions.addWidget(self.find_button)
        actions.addWidget(self.new_button)
        layout.addLayout(actions)

        chips = QHBoxLayout()
        chips.setSpacing(4)
        self.filter_group = QButtonGroup(self)
        self.filter_buttons: dict[StatusLevel | str | None, QPushButton] = {}
        for level, _key in STATUS_FILTERS:
            chip = QPushButton()
            chip.setProperty("role", "chip")
            chip.setCheckable(True)
            chip.setChecked(level is None)
            chip.clicked.connect(self._apply_filter)
            self.filter_group.addButton(chip)
            self.filter_buttons[level] = chip
            chips.addWidget(chip)
        self.check_label = ElidedLabel()
        self.check_label.setProperty("role", "muted")
        self.check_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        chips.addWidget(self.check_label, 1)
        layout.addLayout(chips)

        self.table = QTableWidget(0, SHORTCUTS_COLUMN + 1)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setProperty("role", "embedded")
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(ROW_HEIGHT)
        self.table.setItemDelegateForColumn(STATUS_COLUMN, StatusDotDelegate(self.table))
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.setWordWrap(False)
        header = self.table.horizontalHeader()
        header.setHighlightSections(False)
        header.sectionClicked.connect(self._cycle_sort)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(NAME_COLUMN, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._update_buttons)
        self.table.cellActivated.connect(lambda _row, _column: self.open_selected())
        self.empty_label = QLabel()
        self.empty_label.setProperty("role", "empty")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setWordWrap(True)
        self.list_stack = QStackedWidget()
        self.list_stack.addWidget(self.table)
        self.list_stack.addWidget(self.empty_label)
        # The card draws the rounded border, which a table would cover at the corners.
        list_card = QFrame()
        list_card.setProperty("role", "card")
        card_layout = QVBoxLayout(list_card)
        card_layout.setContentsMargins(1, 4, 1, 4)
        card_layout.addWidget(self.list_stack)
        layout.addWidget(list_card, 1)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status_label)
        layout.addWidget(self._build_details())
        layout.addLayout(self._build_footer())

        self.setCentralWidget(root)
        self.retranslate_ui()

    def _build_details(self) -> QFrame:
        """Create the panel with the selected project and its actions."""

        self.details = QFrame()
        self.details.setProperty("role", "card")
        layout = QVBoxLayout(self.details)
        layout.setContentsMargins(16, 12, 16, 14)
        layout.setSpacing(4)
        self.name_label = ElidedLabel()
        self.name_label.setProperty("role", "name")
        self.reason_label = ElidedLabel()
        self.advice_label = ElidedLabel()
        # One path at a time keeps long paths out of the table.
        self.path_label = ElidedLabel()
        self.path_label.setProperty("role", "muted")
        for label in (self.name_label, self.reason_label, self.advice_label, self.path_label):
            layout.addWidget(label)
        layout.addSpacing(8)

        actions = QHBoxLayout()
        self.open_button = QPushButton()
        self.open_button.setProperty("role", "primary")
        self.open_button.clicked.connect(self.open_selected)
        self.edit_button = QPushButton()
        self.edit_button.clicked.connect(self.edit_selected)
        self.duplicate_button = QPushButton()
        self.duplicate_button.clicked.connect(self.duplicate_selected)
        self.active_button = QPushButton()
        self.active_button.clicked.connect(self.toggle_selected_active)
        self.remove_button = QPushButton()
        self.remove_button.setProperty("role", "danger")
        self.remove_button.clicked.connect(self.remove_selected)
        for button in (
            self.open_button,
            self.edit_button,
            self.duplicate_button,
            self.active_button,
        ):
            actions.addWidget(button)
        # Kept apart from the other actions to avoid a wrong click.
        actions.addStretch()
        actions.addWidget(self.remove_button)
        layout.addLayout(actions)
        return self.details

    def retranslate_ui(self) -> None:
        """Apply the current language and theme to the visible controls."""

        for widget, key in (
            (self.title_label, "projects_title"),
            (self.identity_button, "identity_button"),
            (self.help_button, "help"),
            (self.refresh_button, "refresh"),
            (self.new_button, "project_new"),
            (self.find_button, "project_find_existing"),
            (self.search_computer_action, "projects_search_computer"),
            (self.search_folder_action, "projects_search_folder"),
            (self.old_executables_action, "old_executables_action"),
            (self.open_button, "project_open"),
            (self.edit_button, "project_edit_action"),
            (self.duplicate_button, "project_duplicate"),
            (self.remove_button, "project_remove"),
        ):
            widget.setText(ui_text(key, self.language))
        # Changing the text of a button clears its shortcut.
        self.refresh_button.setShortcut(QKeySequence(Qt.Key.Key_F5))
        self.refresh_button.setToolTip(ui_text("projects_refresh_tooltip", self.language))
        self._show_check_state()
        self.filter_input.setPlaceholderText(ui_text("projects_filter", self.language))
        self._show_header_labels()
        self.language_button.setIcon(QIcon(str(language_flag_path(self.language))))
        self.language_button.setToolTip(ui_text("language_tooltip", self.language))
        set_theme_button_state(self.theme_button, self.current_theme)
        theme_key = (
            "theme_dark_tooltip" if self.current_theme == "light" else "theme_light_tooltip"
        )
        self.theme_button.setToolTip(ui_text(theme_key, self.language))
        self.license_button.setToolTip(ui_text("license_tooltip", self.language))
        self.license_button.setStyleSheet(
            "QPushButton { border: none; padding: 0; font-weight: 600; }"
            "QPushButton:hover { text-decoration: underline; }"
        )
        self._refresh_update_notice()

    def reload_projects(self, select_id: str | None = None) -> None:
        """Read the list again and keep a useful selection."""

        listing = self.store.list_projects()
        self.projects = {project.project_id: project for project in listing.projects}
        active = [project for project in listing.projects if project.active]
        if select_id is None and active:
            select_id = max(active, key=lambda item: item.last_opened).project_id
        self.table.setRowCount(0)
        for row, project in enumerate(listing.projects):
            self.table.insertRow(row)
            self.table.setItem(row, STATUS_COLUMN, QTableWidgetItem())
            name = QTableWidgetItem(project.name)
            name.setData(PROJECT_ID_ROLE, project.project_id)
            name.setToolTip(str(project.project_dir))
            self.table.setItem(row, NAME_COLUMN, name)
            self.table.setItem(row, BACKUP_COLUMN, QTableWidgetItem())
            self._show_status(row, self.statuses.get(project.project_id))
            # One cell holds every button, so the header covers all of them.
            shortcuts = QWidget()
            shortcuts_layout = QHBoxLayout(shortcuts)
            shortcuts_layout.setContentsMargins(0, 0, 8, 0)
            shortcuts_layout.setSpacing(2)
            for label_key, attribute in SHORTCUTS:
                path = getattr(project, attribute)
                text = ui_text(label_key, self.language) if label_key else attribute[:3].upper()
                button = QPushButton(text)
                button.setProperty("role", "shortcut")
                # The column is measured before the style reaches the new buttons.
                button.setMinimumWidth(
                    button.fontMetrics().horizontalAdvance(text) + SHORTCUT_PADDING
                )
                button.setToolTip(str(path or "-"))
                button.setEnabled(path is not None)
                button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                button.clicked.connect(
                    lambda _=False, item=project, name=attribute: self.open_shortcut(item, name)
                )
                shortcuts_layout.addWidget(button)
            self.table.setItem(row, SHORTCUTS_COLUMN, QTableWidgetItem())
            self.table.setCellWidget(row, SHORTCUTS_COLUMN, shortcuts)
            if project.project_id == select_id:
                self.table.selectRow(row)

        message = ""
        if listing.invalid_files:
            self.logger.warning("Unreadable project files: %s", len(listing.invalid_files))
            message = ui_text("projects_invalid", self.language).format(
                files=", ".join(str(path) for path in listing.invalid_files)
            )
        self._show_message(message)
        self._apply_sort()
        self._apply_filter()
        self._scroll_to_selection()
        self.check_statuses()

    def _show_header_labels(self) -> None:
        """Name the columns, with an arrow on the one that sorts the list."""

        for column, key in enumerate(
            ("project_status", "project", "project_last_backup", "project_shortcuts")
        ):
            text = ui_text(key, self.language)
            name = SORT_COLUMNS.get(column)
            if name is not None and name == self.settings.sort_column:
                text += SORT_ARROWS[self.settings.sort_descending]
            item = QTableWidgetItem(text)
            if name is not None:
                item.setToolTip(ui_text("sort_tooltip", self.language))
            self.table.setHorizontalHeaderItem(column, item)

    def _cycle_sort(self, column: int) -> None:
        """Go from ascending to descending and back to the default order."""

        name = SORT_COLUMNS.get(column)
        if name is None:
            return
        if name != self.settings.sort_column:
            self._save_preferences(sort_column=name, sort_descending=False)
        elif not self.settings.sort_descending:
            self._save_preferences(sort_descending=True)
        else:
            self._save_preferences(sort_column="", sort_descending=False)
        self._show_header_labels()
        self._apply_sort()
        self._scroll_to_selection()

    def _scroll_to_selection(self) -> None:
        if self.table.selectedItems():
            self.table.scrollToItem(self.table.item(self.table.currentRow(), NAME_COLUMN))

    def _apply_sort(self) -> None:
        """Move the visible rows; projects without the value stay at the end.

        Inactive projects have no status, so they come last in the default order.
        The rows are created by name, so equal values stay in alphabetical order.
        """

        selection_was_visible = self._selection_is_visible()
        rows = range(self.table.rowCount())
        keys = {row: self._sort_key(row) for row in rows}
        order = sorted(
            (row for row in rows if keys[row] is not None),
            key=keys.get,
            reverse=self.settings.sort_descending,
        ) + sorted(
            (row for row in rows if keys[row] is None),
            key=lambda row: not self._project_at(row).active,
        )
        header = self.table.verticalHeader()
        for position, row in enumerate(order):
            header.moveSection(header.visualIndex(row), position)
        if selection_was_visible:
            self._scroll_to_selection()

    def _selection_is_visible(self) -> bool:
        items = self.table.selectedItems()
        return bool(items) and self.table.viewport().rect().intersects(
            self.table.visualItemRect(items[0])
        )

    def _project_at(self, row: int) -> ProjectRecord:
        return self.projects[self.table.item(row, NAME_COLUMN).data(PROJECT_ID_ROLE)]

    def _sort_key(self, row: int):
        """Return the comparable value of a row, or None when it is unknown."""

        project = self._project_at(row)
        status = self.statuses.get(project.project_id)
        if self.settings.sort_column == "backup":
            return status.last_backup if status else None
        if self.settings.sort_column == "name":
            return project.name.casefold()
        return STATUS_SORT_ORDER.index(status.level) if status else None

    def _show_message(self, message: str) -> None:
        self.status_label.setText(message)
        self.status_label.setVisible(bool(message))

    def check_statuses(self) -> None:
        """Refresh every status in the background, keeping the known ones meanwhile."""

        self.last_status_check = monotonic()
        self.status_checker.start(self._active_projects())
        self._show_check_state()

    def _active_projects(self) -> tuple[ProjectRecord, ...]:
        """Return the projects whose folders are still checked."""

        return tuple(project for project in self.projects.values() if project.active)

    def _refresh_statuses_periodically(self) -> None:
        """Check again while the list is in use, without piling up slow checks."""

        if (
            self.project_window is None
            and self.isVisible()
            and not self.isMinimized()
            and not self.status_checker.running
        ):
            self.check_statuses()

    def _show_check_state(self) -> None:
        """Tell whether a check is running or when the last one finished."""

        running = self.status_checker.running
        if self.sender() is self.status_checker and not running:
            self.last_check_finished = datetime.now()
        active = bool(self._active_projects())
        self.refresh_button.setEnabled(active and not running)
        if running:
            text = ui_text("status_checking", self.language)
        elif active and self.last_check_finished is not None:
            text = ui_text("status_checked_at", self.language).format(
                time=self.last_check_finished.strftime("%H:%M")
            )
        else:
            text = ""
        self.check_label.set_full_text(text)

    def _on_status_checked(self, project: ProjectRecord, status: ProjectStatus) -> None:
        # The project may have been edited or removed while its folders were read.
        if self.projects.get(project.project_id) != project:
            return
        self.statuses[project.project_id] = status
        for row in range(self.table.rowCount()):
            if self.table.item(row, NAME_COLUMN).data(PROJECT_ID_ROLE) == project.project_id:
                self._show_status(row, status)
        self._apply_filter()

    def _show_status(self, row: int, status: ProjectStatus | None) -> None:
        """Show the status color, its explanation, and the date found in ATU."""

        dot = self.table.item(row, STATUS_COLUMN)
        level = status.level if status else None
        dot.setForeground(QColor(STATUS_COLORS[self.current_theme][level]))
        project = self._project_at(row)
        if not project.active:
            self.table.item(row, NAME_COLUMN).setForeground(
                QApplication.palette().placeholderText()
            )
        text = _status_text(project, status, self.language)
        dot.setToolTip(text)
        dot.setData(Qt.ItemDataRole.AccessibleTextRole, text)
        last_backup = status.last_backup if status else None
        self.table.item(row, BACKUP_COLUMN).setText(_format_time(last_backup))

    def _selected_filter(self) -> StatusLevel | str | None:
        return next(
            level for level, chip in self.filter_buttons.items() if chip.isChecked()
        )

    def _apply_filter(self) -> None:
        """Hide rows outside the status filter or without the filter text."""

        text = self.filter_input.text().strip().casefold()
        wanted = self._selected_filter()
        shown = 0
        for row in range(self.table.rowCount()):
            project = self._project_at(row)
            status = self.statuses.get(project.project_id)
            if wanted == INACTIVE_FILTER:
                matches = not project.active
            else:
                matches = wanted is None or (status is not None and status.level == wanted)
            visible = matches and (
                text in project.name.casefold() or text in str(project.project_dir).casefold()
            )
            self.table.setRowHidden(row, not visible)
            shown += visible
        self.empty_label.setText(
            ui_text("projects_no_match" if self.projects else "projects_empty", self.language)
        )
        self.list_stack.setCurrentWidget(self.table if shown else self.empty_label)
        self._update_filter_counts()
        self._update_buttons()

    def _update_filter_counts(self) -> None:
        """Show how many projects are in each status."""

        levels = [
            self.statuses[project.project_id].level
            for project in self._active_projects()
            if project.project_id in self.statuses
        ]
        total = len(self.projects)
        counts = {None: total, INACTIVE_FILTER: total - len(self._active_projects())}
        for level, key in STATUS_FILTERS:
            chip = self.filter_buttons[level]
            count = counts[level] if level in counts else levels.count(level)
            chip.setText(f"{ui_text(key, self.language)}  {count}")
            if level not in counts:
                chip.setIcon(status_dot_icon(STATUS_COLORS[self.current_theme][level]))
            # The selected chip is bold, and Qt keeps the width of the regular text.
            bold = QFont(chip.font())
            bold.setWeight(QFont.Weight.DemiBold)
            icon_width = 0 if chip.icon().isNull() else chip.iconSize().width() + CHIP_ICON_GAP
            chip.setMinimumWidth(
                QFontMetrics(bold).horizontalAdvance(chip.text()) + icon_width + CHIP_PADDING
            )

    def selected_project(self) -> ProjectRecord | None:
        """Return the visible selected project."""

        row = self.table.currentRow()
        if row < 0 or self.table.isRowHidden(row) or not self.table.selectedItems():
            return None
        return self.projects.get(self.table.item(row, NAME_COLUMN).data(PROJECT_ID_ROLE))

    def _update_buttons(self) -> None:
        project = self.selected_project()
        enabled = project is not None
        self.details.setVisible(bool(self.projects))
        self.path_label.set_full_text(str(project.project_dir) if project else "")
        status = self.statuses.get(project.project_id) if project else None
        self.advice_label.setVisible(
            status is not None and status.level == StatusLevel.ATU_NEWER
        )
        self.advice_label.set_full_text(ui_text("status_atu_newer_advice", self.language))
        if project is None:
            self.name_label.set_full_text(ui_text("project_select_hint", self.language))
            self.reason_label.set_full_text("")
        else:
            self.name_label.set_full_text(project.name)
            reason = _status_text(project, status, self.language)
            first, *others = reason.splitlines()
            if status is not None and status.issues:
                first, *others = _issue_lines(status, self.language)
            self.reason_label.set_full_text(f"{first} (+{len(others)})" if others else first)
            self.reason_label.setToolTip(reason)
        for button in (
            self.open_button,
            self.edit_button,
            self.duplicate_button,
            self.active_button,
            self.remove_button,
        ):
            button.setEnabled(enabled)
        action = "project_deactivate" if project is None or project.active else "project_activate"
        self.active_button.setText(ui_text(action, self.language))
        self.active_button.setToolTip(ui_text(f"{action}_tooltip", self.language))

    def run_startup_dialogs(self) -> None:
        """Show first-run guidance over the list."""

        if not self.settings.show_startup_instructions:
            return
        dialog = StartupInstructionsDialog(language=self.language, central=True, parent=self)
        dialog.exec()
        self.language = dialog.language
        self._save_preferences(
            language=dialog.language,
            show_startup_instructions=not dialog.do_not_show_again,
        )
        self.retranslate_ui()
        self.reload_projects()

    def _save_preferences(self, **changes) -> None:
        """Persist shared preferences without losing concurrent name changes."""

        self.settings = replace(self.store.load_settings(), **changes)
        try:
            self.store.save_settings(self.settings)
        except ProjectStoreError as exc:
            self._show_operation_error(exc)

    def toggle_language(self) -> None:
        self.language = "en_US" if self.language == "pt_BR" else "pt_BR"
        self._save_preferences(language=self.language)
        self.retranslate_ui()
        self._reload_keeping_selection()

    def toggle_theme(self) -> None:
        theme = "dark" if self.current_theme == "light" else "light"
        self.current_theme = apply_theme(QApplication.instance(), theme)
        sync_native_title_bar(self, self.current_theme)
        self._save_preferences(theme=theme)
        self.retranslate_ui()
        self._reload_keeping_selection()

    def edit_identity(self) -> None:
        """Edit the collaborator name used by every project."""

        IdentityDialog(store=self.store, language=self.language, parent=self).exec()
        self.settings = self.store.load_settings()

    def create_project(self) -> None:
        project = self._run_project_dialog(ProjectDialog(
            store=self.store, language=self.language, parent=self
        ))
        if project is not None:
            self._offer_old_executables((project.project_dir,))

    def edit_selected(self) -> None:
        project = self.selected_project()
        if project is not None:
            self._run_project_dialog(ProjectDialog(
                store=self.store, project=project, language=self.language, parent=self
            ))

    def duplicate_selected(self) -> None:
        """Create a project that reuses the settings of the selected one."""

        project = self.selected_project()
        if project is None:
            return
        template = replace(
            project,
            name=ui_text("project_copy_name", self.language).format(name=project.name),
        )
        self._run_project_dialog(ProjectDialog(
            store=self.store,
            project=template,
            is_new=True,
            language=self.language,
            parent=self,
        ))

    def _run_project_dialog(self, dialog: ProjectDialog) -> ProjectRecord | None:
        """Show a project form and refresh the list after saving."""

        dialog.exec()
        self.settings = self.store.load_settings()
        if dialog.project is not None:
            self.statuses.pop(dialog.project.project_id, None)
            self.reload_projects(dialog.project.project_id)
        return dialog.project

    def toggle_selected_active(self) -> None:
        """Keep a finished project registered, without checking its folders."""

        project = self.selected_project()
        if project is None:
            return
        try:
            self.store.save_project(replace(project, active=not project.active))
        except ProjectStoreError as exc:
            self._show_operation_error(exc)
        self.statuses.pop(project.project_id, None)
        self.reload_projects(project.project_id)

    def remove_selected(self) -> None:
        """Remove only the registration after confirmation."""

        project = self.selected_project()
        if project is None:
            return
        answer = question_yes_no(
            self,
            title=ui_text("project_remove", self.language),
            text=ui_text("project_remove_confirm", self.language).format(name=project.name),
            language=self.language,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.store.remove_project(project.project_id)
        except ProjectStoreError as exc:
            self._show_operation_error(exc)
        self.reload_projects()

    def open_selected(self) -> None:
        project = self.selected_project()
        if project is not None:
            self.open_project(project)

    def open_project(self, project: ProjectRecord) -> None:
        """Open one project in the backup window, fixing incomplete data first."""

        if self.project_window is not None:
            return
        folder_missing = not project.project_dir.is_dir()
        if folder_missing:
            QMessageBox.warning(
                self,
                ui_text("project_edit", self.language),
                ui_text("project_folder_missing", self.language).format(
                    path=project.project_dir
                ),
            )
        if (
            folder_missing
            or not project.is_configured
            or not self.store.load_settings().has_identity
        ):
            project = self._run_project_dialog(ProjectDialog(
                store=self.store, project=project, language=self.language, parent=self
            ))
            if project is None:
                return
        config_store = ProjectConfigStore(self.store, project)
        try:
            config_store.save_project(replace(project, last_opened=timestamp_now()))
        except ProjectStoreError as exc:
            self._show_operation_error(exc)
            return

        window = MainWindow(project_store=config_store, auto_startup_dialogs=False)
        window.project_closed.connect(self.return_to_projects)
        self.project_window = window
        if self.update_result is not None:
            window._on_update_check_finished(self.update_result)
        # The list stays visible behind, but cannot change the open project.
        self.centralWidget().setEnabled(False)
        self._show_message(
            ui_text("project_window_open", self.language).format(name=project.name)
        )
        window.move(self.pos() + QPoint(OPEN_WINDOW_OFFSET, OPEN_WINDOW_OFFSET))
        window.show()
        window.activateWindow()

    def changeEvent(self, event) -> None:  # noqa: N802 - Qt API
        """Bring the open project forward when the user goes back to the list."""

        super().changeEvent(event)
        if (
            event.type() == QEvent.Type.ActivationChange
            and self.isActiveWindow()
        ):
            if self.project_window is not None:
                QTimer.singleShot(0, self._focus_project_window)
            elif monotonic() - self.last_status_check > STATUS_RECHECK_SECONDS:
                self.check_statuses()

    def _focus_project_window(self) -> None:
        if self.project_window is not None and QApplication.activeModalWidget() is None:
            if self.project_window.isMinimized():
                self.project_window.showNormal()
            self.project_window.raise_()
            self.project_window.activateWindow()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt API
        """Close the open project first, so nothing is left without its list."""

        if self.project_window is not None and not self.project_window.close():
            event.ignore()
            return
        self.status_timer.stop()
        self.status_checker.stop()
        super().closeEvent(event)

    def return_to_projects(self) -> None:
        """Enable the refreshed list after the project window closes."""

        window = self.project_window
        if window is None:
            return
        self.project_window = None
        self.settings = self.store.load_settings()
        self.language = self.settings.language
        self.current_theme = window.current_theme
        sync_native_title_bar(self, self.current_theme)
        self.centralWidget().setEnabled(True)
        self.retranslate_ui()
        project_id = window.project_store.project.project_id
        self.statuses.pop(project_id, None)
        self.reload_projects(project_id)
        # The reference keeps Python from destroying a window with a running thread.
        self.retired_windows.append(window)
        window.destroyed.connect(lambda _=None, item=window: self.retired_windows.remove(item))
        window.retire()
        self.activateWindow()

    def open_shortcut(self, project: ProjectRecord, attribute: str) -> None:
        """Open the project, ATU, or HIS folder in Explorer."""

        folder = getattr(project, attribute)
        if attribute == "project_dir" and not folder.is_dir():
            # Never offer to create it: a new empty folder would hide the problem.
            QMessageBox.warning(
                self,
                ui_text("project_edit", self.language),
                ui_text("project_folder_missing", self.language).format(path=folder),
            )
            return
        self.open_folder(folder, SHORTCUT_LABEL_KEYS.get(attribute, "project_folder"))

    def _on_update_check_finished(self, result) -> None:
        """Show the notice here and in the project that is already open."""

        super()._on_update_check_finished(result)
        if self.project_window is not None:
            self.project_window._on_update_check_finished(result)

    def offer_local_folder(self, folder: Path) -> None:
        """Offer to register the folder of a window opened in the original mode."""

        existing = self.store.find_by_folder(folder)
        if existing is not None:
            self.reload_projects(existing.project_id)
            return
        if read_local_config(folder) is None:
            return
        answer = question_yes_no(
            self,
            title=ui_text("projects_title", self.language),
            text=ui_text("projects_register_local", self.language).format(path=folder),
            language=self.language,
            default_button=QMessageBox.StandardButton.Yes,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._import_folders((folder,))

    def search_computer(self) -> None:
        """Search every local disk for projects that already have a config.json."""

        self._start_search(fixed_drives())

    def search_folder(self) -> None:
        """Search one folder, which may be on a network or removable drive."""

        root = QFileDialog.getExistingDirectory(
            self, ui_text("select_folder_title", self.language)
        )
        if root:
            self._start_search((Path(root),))

    def _start_search(self, roots: tuple[Path, ...]) -> None:
        if self.search_thread is not None:
            return
        self.search_dialog = QProgressDialog(
            ui_text("projects_search_running", self.language).format(visited=0, found=0),
            ui_text("cancel", self.language),
            0,
            0,
            self,
        )
        self.search_dialog.setWindowTitle(ui_text("project_find_existing", self.language))
        self.search_dialog.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.search_dialog.setMinimumDuration(0)
        self.search_thread = QThread(self)
        self.search_worker = FolderSearchWorker(roots)
        self.search_dialog.canceled.connect(self._cancel_search)
        self.search_worker.moveToThread(self.search_thread)
        self.search_thread.started.connect(self.search_worker.run)
        self.search_worker.progress.connect(self._on_search_progress)
        self.search_worker.finished.connect(self._on_search_finished)
        self.search_worker.finished.connect(self.search_worker.deleteLater)
        self.search_worker.finished.connect(self.search_thread.quit)
        self.search_thread.finished.connect(self.search_thread.deleteLater)
        self.search_thread.finished.connect(self._clear_search)
        self.search_thread.start()
        self.search_dialog.show()

    def _on_search_progress(self, visited: int, found: int) -> None:
        if self.search_dialog is not None:
            self.search_dialog.setLabelText(
                ui_text("projects_search_running", self.language).format(
                    visited=visited, found=found
                )
            )

    def _cancel_search(self) -> None:
        if self.search_worker is not None:
            self.search_worker.request_cancel()

    def _clear_search(self) -> None:
        self.search_thread = None
        self.search_worker = None

    def _on_search_finished(self, folders: tuple[Path, ...]) -> None:
        """Confirm the found folders before registering them."""

        canceled = self.search_worker is not None and self.search_worker.canceled
        if self.search_dialog is not None:
            self.search_dialog.blockSignals(True)
            self.search_dialog.close()
            self.search_dialog = None
        if canceled:
            return
        # Leave the worker signal before opening modal dialogs.
        QTimer.singleShot(0, lambda: self.confirm_found_folders(folders))

    def confirm_found_folders(self, folders: tuple[Path, ...]) -> None:
        title = ui_text("project_find_existing", self.language)
        new_folders = tuple(
            folder for folder in folders if self.store.find_by_folder(folder) is None
        )
        if not new_folders:
            QMessageBox.information(self, title, ui_text("projects_none_found", self.language))
            return
        dialog = FoundProjectsDialog(new_folders, language=self.language, parent=self)
        if dialog.exec() == FoundProjectsDialog.DialogCode.Accepted:
            self._import_folders(dialog.selected_paths())

    def _import_folders(self, folders: tuple[Path, ...]) -> None:
        """Register folders from their config.json files."""

        imported: tuple[ProjectRecord, ...] = ()
        try:
            imported = self.store.import_local_configs(folders)
        except (ProjectStoreError, ConfigError, OSError, ValueError) as exc:
            self._show_operation_error(exc)
        self.settings = self.store.load_settings()
        self.reload_projects(imported[0].project_id if imported else None)
        self._offer_old_executables(project.project_dir for project in imported)

    def review_old_executables(self) -> None:
        """Look for old executables in every registered project folder."""

        folders = [project.project_dir for project in self._active_projects()]
        if not self._offer_old_executables(folders):
            QMessageBox.information(
                self,
                ui_text("old_executables_title", self.language),
                ui_text("old_executables_none", self.language),
            )

    def _offer_old_executables(self, folders: Iterable[Path]) -> bool:
        """Let the user recycle old executables; return whether any was found."""

        executables = find_old_executables(folders)
        if not executables:
            return False
        dialog = OldExecutablesDialog(executables, language=self.language, parent=self)
        if dialog.exec() != OldExecutablesDialog.DialogCode.Accepted:
            return True
        failed = []
        for path in dialog.selected_paths():
            # Qt refuses files that cannot be recycled instead of deleting them.
            if QFile(str(path)).moveToTrash():
                self.logger.info("Old executable moved to the Recycle Bin")
            else:
                self.logger.warning("Old executable could not be moved to the Recycle Bin")
                failed.append(str(path))
        if failed:
            QMessageBox.warning(
                self,
                ui_text("old_executables_title", self.language),
                ui_text("old_executables_failed", self.language).format(
                    paths="\n".join(failed)
                ),
            )
        return True

    def _reload_keeping_selection(self) -> None:
        project = self.selected_project()
        self.reload_projects(project.project_id if project else None)

    def _show_operation_error(self, error: Exception) -> None:
        self.logger.error("Project list operation failed: %s", error)
        QMessageBox.warning(
            self,
            ui_text("projects_title", self.language),
            ui_text("projects_operation_failed", self.language).format(error=error),
        )


def _status_text(project: ProjectRecord, status: ProjectStatus | None, language: str) -> str:
    """Explain a status for the tooltip."""

    if not project.active:
        return ui_text("status_inactive", language)
    lines = _issue_lines(status, language)
    if status is not None and status.level == StatusLevel.ATU_NEWER:
        lines.append(ui_text("status_atu_newer_advice", language))
    return "\n".join(lines)


def _issue_lines(status: ProjectStatus | None, language: str) -> list[str]:
    """Return one line for each issue, or the overall state."""

    if status is None:
        return [ui_text("status_checking", language)]
    if not status.issues:
        return [ui_text("status_ok", language)]
    lines = [
        ui_text(f"status_{issue.reason}", language).format(
            detail=issue.detail,
            file_time=_format_time(issue.file_time),
            backup_time=_format_time(issue.backup_time),
        )
        for issue in status.issues[:MAX_ISSUES_SHOWN]
    ]
    if len(status.issues) > MAX_ISSUES_SHOWN:
        lines.append(f"... +{len(status.issues) - MAX_ISSUES_SHOWN}")
    return lines


def _format_time(value: datetime | None) -> str:
    return value.strftime(DATE_FORMAT) if value else "-"
