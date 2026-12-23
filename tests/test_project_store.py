from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

import pytest

from src.config import project_store as project_store_module
from src.config.config_manager import AppConfig, HistoryCleanupConfig, save_config
from src.config.project_store import (
    DuplicateProjectError,
    ProjectConfigStore,
    ProjectRecord,
    ProjectStore,
    ProjectStoreError,
    SharedSettings,
    find_local_config_folders,
)


def _project(tmp_path: Path, name: str = "SE-AAA") -> ProjectRecord:
    folder = tmp_path / name
    folder.mkdir(parents=True, exist_ok=True)
    return ProjectRecord(
        name=name,
        project_dir=folder,
        atu_path=tmp_path / "ATU",
        his_path=tmp_path / "HIS",
        project_types=("sel", "ingeteam"),
        software_versions={"ingeteam": "5.5.4"},
        history_cleanup=HistoryCleanupConfig(retention_days=90),
        verify_onedrive_sync=False,
    )


def _local_project(folder: Path) -> Path:
    folder.mkdir(parents=True)
    save_config(
        folder / "config.json",
        AppConfig(
            collaborator="NOME SOBRENOME",
            atu_path=folder / "ATU",
            his_path=folder / "HIS",
            project_types=("digsi5",),
            history_cleanup=HistoryCleanupConfig(retention_days=15),
            verify_onedrive_sync=False,
        ),
    )
    return folder


@pytest.fixture
def store(tmp_path: Path) -> ProjectStore:
    return ProjectStore(tmp_path / "data")


def test_project_round_trip_keeps_every_field(store: ProjectStore, tmp_path: Path) -> None:
    project = _project(tmp_path)

    store.save_project(project)

    assert store.load_project(project.project_id) == project
    assert store.list_projects().projects == (project,)


def test_damaged_project_is_reported_and_kept(store: ProjectStore, tmp_path: Path) -> None:
    project = _project(tmp_path)
    store.save_project(project)
    damaged = store.projects_dir / "damaged.json"
    damaged.write_text("{", encoding="utf-8")

    listing = store.list_projects()

    assert listing.projects == (project,)
    assert listing.invalid_files == (damaged,)
    assert damaged.exists()


def test_same_folder_cannot_be_registered_twice(store: ProjectStore, tmp_path: Path) -> None:
    project = _project(tmp_path)
    store.save_project(project)
    same_folder = Path(str(project.project_dir).upper())

    with pytest.raises(DuplicateProjectError) as error:
        store.save_project(ProjectRecord(name="OUTRO", project_dir=same_folder))

    assert error.value.existing == project
    store.save_project(replace(project, name="NOVO NOME"))


def test_config_store_splits_shared_and_project_settings(
    store: ProjectStore, tmp_path: Path
) -> None:
    first, second = _project(tmp_path), _project(tmp_path, "SE-BBB")
    store.save_project(first)
    store.save_project(second)
    store.save_settings(SharedSettings(first_name="NOME", last_name="SOBRENOME"))
    config_store = ProjectConfigStore(store, first)
    config = config_store.load()

    config_store.save(replace(config, theme="dark", project_types=("digsi5",)))

    other = ProjectConfigStore(store, second).load()
    assert store.load_project(first.project_id).project_types == ("digsi5",)
    assert other.project_types == ("sel", "ingeteam")
    assert other.theme == "dark"
    assert other.collaborator == "NOME SOBRENOME"


def test_project_without_storage_has_no_runtime_config(
    store: ProjectStore, tmp_path: Path
) -> None:
    store.save_settings(SharedSettings(first_name="NOME", last_name="SOBRENOME"))
    project = replace(_project(tmp_path), atu_path=None)
    store.save_project(project)

    loaded = store.load_project(project.project_id)

    assert not loaded.is_configured
    assert ProjectConfigStore(store, loaded).load() is None


def test_import_local_config_keeps_original_and_settings(
    store: ProjectStore, tmp_path: Path
) -> None:
    folder = _local_project(tmp_path / "SE-CCC")
    original = (folder / "config.json").read_bytes()

    (project,) = store.import_local_configs((folder,))

    assert (folder / "config.json").read_bytes() == original
    assert project.name == "SE-CCC"
    assert project.project_types == ("digsi5",)
    assert project.history_cleanup.retention_days == 15
    assert project.verify_onedrive_sync is False
    assert store.load_settings().has_identity
    assert store.import_local_configs((folder,)) == ()


def test_search_finds_only_valid_configs(tmp_path: Path) -> None:
    near = _local_project(tmp_path / "SE-AAA")
    deep = _local_project(tmp_path / "a" / "b" / "c" / "d" / "SE-BBB")
    _local_project(tmp_path / "AppData" / "SE-FORA")
    unrelated = tmp_path / "other"
    unrelated.mkdir()
    (unrelated / "config.json").write_text("[]", encoding="utf-8")

    assert set(find_local_config_folders((tmp_path, near))) == {near, deep}
    assert find_local_config_folders((tmp_path,), on_folder=lambda *_: False) == ()


def test_search_does_not_download_unrelated_cloud_files(tmp_path: Path, monkeypatch) -> None:
    unrelated = _local_project(tmp_path / "other")
    project = _local_project(tmp_path / "SE-AAA")
    (project / "IED_Backup_Manager.exe").touch()
    monkeypatch.setattr(project_store_module, "CLOUD_ONLY_ATTRIBUTES", 0xFFFFFFFF)

    assert unrelated.is_dir()
    assert find_local_config_folders((tmp_path,)) == (project,)


def test_failed_write_keeps_previous_file(
    monkeypatch, store: ProjectStore, tmp_path: Path
) -> None:
    project = _project(tmp_path)
    store.save_project(project)

    def fail(*_args):
        raise PermissionError("locked")

    monkeypatch.setattr("os.replace", fail)
    monkeypatch.setattr("time.sleep", lambda _seconds: None)
    with pytest.raises(ProjectStoreError):
        store.save_project(replace(project, name="NOVO"))

    assert store.load_project(project.project_id).name == "SE-AAA"
    assert list(store.projects_dir.glob("*.tmp")) == []


def test_damaged_settings_are_copied_before_defaults(store: ProjectStore) -> None:
    store.root.mkdir(parents=True)
    store.settings_path.write_text("{broken", encoding="utf-8")

    assert store.load_settings() == SharedSettings()
    copy = store.root / "settings.invalid.json"
    assert copy.read_text(encoding="utf-8") == "{broken"


def test_removing_project_keeps_its_files(store: ProjectStore, tmp_path: Path) -> None:
    project = _project(tmp_path)
    store.save_project(project)

    store.remove_project(project.project_id)

    assert store.list_projects().projects == ()
    assert project.project_dir.is_dir()


def test_damaged_files_are_recovered_from_their_copies(
    store: ProjectStore, tmp_path: Path
) -> None:
    project = _project(tmp_path)
    settings = SharedSettings(first_name="NOME", last_name="SOBRENOME")
    store.save_project(project)
    store.save_settings(settings)

    # What an interrupted write can leave behind: the right size, only zeros.
    [project_file] = store.projects_dir.glob("*.json")
    project_file.write_bytes(bytes(project_file.stat().st_size))
    store.settings_path.write_bytes(bytes(store.settings_path.stat().st_size))

    listing = store.list_projects()
    assert listing.projects == (project,)
    assert listing.invalid_files == ()
    assert store.load_settings() == settings


def test_removed_project_does_not_come_back_from_its_copy(
    store: ProjectStore, tmp_path: Path
) -> None:
    project = _project(tmp_path)
    store.save_project(project)

    store.remove_project(project.project_id)

    assert list(store.projects_dir.iterdir()) == []


def test_locked_project_does_not_return_old_data(
    store: ProjectStore, tmp_path: Path, monkeypatch
) -> None:
    project = _project(tmp_path)
    store.save_project(project)
    real_read = Path.read_text

    def locked(self, *args, **kwargs):
        if self.suffix == ".json":
            raise PermissionError("in use")
        return real_read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", locked)
    monkeypatch.setattr("time.sleep", lambda _seconds: None)

    with pytest.raises(ProjectStoreError):
        store.load_project(project.project_id)


def test_outdated_copy_is_dropped_when_it_cannot_be_updated(
    store: ProjectStore, tmp_path: Path, monkeypatch
) -> None:
    project = _project(tmp_path)
    store.save_project(project)
    real_replace = os.replace

    def fail_copy(source, target):
        if str(target).endswith(".bak"):
            raise OSError("disk full")
        real_replace(source, target)

    monkeypatch.setattr("os.replace", fail_copy)
    store.save_project(replace(project, atu_path=tmp_path / "ATU-NOVO"))

    assert store.load_project(project.project_id).atu_path == tmp_path / "ATU-NOVO"
    assert list(store.projects_dir.glob("*.bak")) == []
