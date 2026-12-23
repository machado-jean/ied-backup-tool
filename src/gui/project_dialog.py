"""Dialogs used to register projects and the collaborator name."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.config.project_store import (
    DuplicateProjectError,
    ProjectRecord,
    ProjectStore,
    ProjectStoreError,
    read_local_config,
    record_from_config,
)
from src.core.i18n import DEFAULT_LANGUAGE, ui_text
from src.core.naming import normalize_person_name_part
from src.core.project_types.registry import detect_project_types
from src.gui.storage_paths import confirm_storage_paths_ready


class _FormDialog(QDialog):
    """Small form with translated Save/Cancel buttons."""

    def __init__(self, *, title: str, language: str, parent: QWidget | None) -> None:
        super().__init__(parent)
        self.language = language
        self.setWindowTitle(title)
        self.setMinimumWidth(620)
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(20, 20, 20, 16)
        self.main_layout.setSpacing(14)
        self.form = QFormLayout()
        self.main_layout.addLayout(self.form)

    def _add_buttons(self) -> None:
        buttons = QHBoxLayout()
        buttons.addStretch()
        save_button = QPushButton(ui_text("save", self.language))
        save_button.setProperty("role", "primary")
        save_button.setDefault(True)
        save_button.clicked.connect(self.save)
        cancel_button = QPushButton(ui_text("cancel", self.language))
        cancel_button.clicked.connect(self.reject)
        buttons.addWidget(save_button)
        buttons.addWidget(cancel_button)
        self.main_layout.addLayout(buttons)

    def _require(self, fields: dict[str, QLineEdit]) -> bool:
        """Warn about empty fields and return whether all were filled."""

        missing = [
            ui_text(key, self.language) for key, field in fields.items() if not field.text().strip()
        ]
        if missing:
            QMessageBox.warning(
                self,
                ui_text("required_fields", self.language),
                f"{ui_text('fill_fields', self.language)}: {', '.join(missing)}",
            )
        return not missing

    def _show_save_error(self, message: str) -> None:
        QMessageBox.warning(self, self.windowTitle(), message)

    def save(self) -> None:
        raise NotImplementedError


class IdentityDialog(_FormDialog):
    """Edit the collaborator name shared by every project."""

    def __init__(
        self,
        *,
        store: ProjectStore,
        language: str = DEFAULT_LANGUAGE,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(
            title=ui_text("identity_title", language), language=language, parent=parent
        )
        self.store = store
        settings = store.load_settings()
        self.first_name_input = QLineEdit(settings.first_name)
        self.last_name_input = QLineEdit(settings.last_name)
        self.form.addRow(QLabel(ui_text("identity_message", language)))
        self.form.addRow(ui_text("first_name", language), self.first_name_input)
        self.form.addRow(ui_text("last_name", language), self.last_name_input)
        self._add_buttons()

    def save(self) -> None:
        """Validate and store the shared name."""

        if not self._require(
            {"first_name": self.first_name_input, "last_name": self.last_name_input}
        ):
            return
        try:
            _save_identity(self.store, self.first_name_input, self.last_name_input)
        except ProjectStoreError as exc:
            self._show_save_error(
                ui_text("project_save_failed", self.language).format(error=exc)
            )
            return
        self.accept()


class ProjectDialog(_FormDialog):
    """Create or edit one project and its folders."""

    def __init__(
        self,
        *,
        store: ProjectStore,
        project: ProjectRecord | None = None,
        is_new: bool = False,
        language: str = DEFAULT_LANGUAGE,
        parent: QWidget | None = None,
    ) -> None:
        """Edit ``project``; with ``is_new`` it is only a template for a new one."""

        creating = project is None or is_new
        super().__init__(
            title=ui_text("project_new" if creating else "project_edit", language),
            language=language,
            parent=parent,
        )
        self.store = store
        self.creating = creating
        self.base = project
        self.project: ProjectRecord | None = None

        self.name_input = QLineEdit(project.name if project else "")
        self.folder_input = QLineEdit(
            str(project.project_dir) if project and not is_new else ""
        )
        self.atu_input = QLineEdit(str(project.atu_path or "") if project else "")
        self.his_input = QLineEdit(str(project.his_path or "") if project else "")
        self.imported_label = QLabel(ui_text("project_config_loaded", language))
        self.imported_label.setWordWrap(True)
        self.imported_label.setVisible(False)

        self.form.addRow(
            ui_text("project_folder", language),
            self._path_row(self.folder_input, self._project_folder_selected),
        )
        self.form.addRow(ui_text("project_name", language), self.name_input)
        self.form.addRow(ui_text("atu_folder", language), self._path_row(self.atu_input))
        self.form.addRow(ui_text("his_folder", language), self._path_row(self.his_input))

        # Asked here only once: afterwards the name is shared by every project.
        self.needs_identity = not store.load_settings().has_identity
        if self.needs_identity:
            # Created only when shown: a field without a parent can outlive the
            # application object and crash the process on exit.
            self.first_name_input = QLineEdit()
            self.last_name_input = QLineEdit()
            self.form.addRow(ui_text("first_name", language), self.first_name_input)
            self.form.addRow(ui_text("last_name", language), self.last_name_input)
        self.main_layout.addWidget(self.imported_label)
        self._add_buttons()
        self.folder_input.editingFinished.connect(self._project_folder_selected)

    def _path_row(self, field: QLineEdit, on_selected=None) -> QHBoxLayout:
        """Build a path input with a folder picker."""

        def select_folder() -> None:
            folder = QFileDialog.getExistingDirectory(
                self, ui_text("select_folder_title", self.language), field.text()
            )
            if folder:
                field.setText(str(Path(folder)))
                if on_selected is not None:
                    on_selected()

        row = QHBoxLayout()
        button = QPushButton(ui_text("select", self.language))
        button.setAutoDefault(False)
        button.clicked.connect(select_folder)
        row.addWidget(field)
        row.addWidget(button)
        return row

    def _project_folder_selected(self) -> None:
        """Suggest a name and reuse an existing config.json for a new project."""

        text = self.folder_input.text().strip()
        if not self.creating or not text:
            return
        folder = Path(text)
        if self.base is None and not self.name_input.text().strip():
            self.name_input.setText(folder.name)
        config = read_local_config(folder)
        self.imported_label.setVisible(config is not None)
        if config is None:
            return
        values = [
            (self.atu_input, str(config.atu_path)),
            (self.his_input, str(config.his_path)),
        ]
        if self.needs_identity:
            values += [
                (self.first_name_input, config.collaborator_first_name),
                (self.last_name_input, config.collaborator_last_name),
            ]
        for field, value in values:
            if not field.text().strip():
                field.setText(value)

    def save(self) -> None:
        """Validate the folders and store the project."""

        fields = {
            "project_folder": self.folder_input,
            "project_name": self.name_input,
            "atu_folder": self.atu_input,
            "his_folder": self.his_input,
        }
        if self.needs_identity:
            fields |= {"first_name": self.first_name_input, "last_name": self.last_name_input}
        if not self._require(fields):
            return

        folder = Path(self.folder_input.text().strip())
        if not folder.is_absolute() or not folder.is_dir():
            self._show_save_error(ui_text("project_folder_invalid", self.language))
            return
        existing = self.store.find_by_folder(folder)
        own_id = None if self.creating or self.base is None else self.base.project_id
        if existing is not None and existing.project_id != own_id:
            self._show_duplicate(existing)
            return
        atu = Path(self.atu_input.text().strip())
        his = Path(self.his_input.text().strip())
        if not confirm_storage_paths_ready(
            parent=self,
            atu_path=atu,
            his_path=his,
            language=self.language,
        ):
            return

        record = replace(
            self._base_record(folder),
            name=self.name_input.text().strip(),
            project_dir=folder,
            atu_path=atu,
            his_path=his,
        )
        if self.creating and not record.project_types:
            record = replace(record, project_types=detect_project_types(folder))
        try:
            if self.needs_identity:
                _save_identity(self.store, self.first_name_input, self.last_name_input)
            self.store.save_project(record)
        except DuplicateProjectError as exc:
            self._show_duplicate(exc.existing)
            return
        except ProjectStoreError as exc:
            self._show_save_error(
                ui_text("project_save_failed", self.language).format(error=exc)
            )
            return
        self.project = record
        self.accept()

    def _base_record(self, folder: Path) -> ProjectRecord:
        """Return the settings the form does not show."""

        if self.base is not None and not self.creating:
            return self.base
        config = read_local_config(folder)
        if config is not None:
            return record_from_config(config, folder)
        blank = ProjectRecord(name=folder.name, project_dir=folder)
        if self.base is None:
            return blank
        return replace(
            self.base,
            project_id=blank.project_id,
            last_opened="",
            active=True,
            synced_folder_notified=False,
        )

    def _show_duplicate(self, existing: ProjectRecord) -> None:
        self._show_save_error(
            ui_text("project_folder_duplicate", self.language).format(name=existing.name)
        )


def _save_identity(store: ProjectStore, first_name: QLineEdit, last_name: QLineEdit) -> None:
    store.save_settings(
        replace(
            store.load_settings(),
            first_name=normalize_person_name_part(first_name.text()),
            last_name=normalize_person_name_part(last_name.text()),
        )
    )
