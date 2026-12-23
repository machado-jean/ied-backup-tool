# IED Backup Manager architecture

[Português](ARQUITETURA.md) | [English](ARCHITECTURE.en.md)

## Goal

The architecture separates presentation, coordination, and backup rules so
integrity-critical decisions can be tested without the Qt window.

```text
PySide6 GUI                 CLI (`src/main.py`)
       \                         /
          application and planning services
                       |
              `src/core/` domain
                       |
 project adapters + ZIP + filesystem + local configuration
```

The UI is not the source of truth for naming, identity, versioning, or file
movement. Those rules belong to the core and project-type adapters.

## Main boundaries

- `src/config/`: local `config.json` loading, validation, and persistence, plus
  the central project list (`project_store.py`) stored under `%LOCALAPPDATA%`;
- `src/core/`: planning, execution, metadata, integrity, storage, cleanup,
  logging, internationalisation, and update checks;
- `src/core/project_types/`: manufacturer/family-specific detection, version,
  and inclusion rules;
- `src/gui/`: PySide6 presentation, workers, dialogs, and UI coordination;
- `src/main.py`: command-line entry point;
- `tests/`: behavioural regression suite.

`backup_planner.py` and `backup_service.py` build read-only plans;
`backup_executor.py`, `zipper.py`, and `storage.py` execute validated plans.
`backup_application_service.py` keeps preview validation and planning usable
without Qt widgets. Long-running preview, backup, OneDrive sync, and update
operations use dedicated workers.

`projects_window.py` lists projects and opens one at a time in `main_window.py`.
`ProjectConfigStore` and `LocalConfigStore` give that window the same `AppConfig`,
wherever it is stored. A project window is destroyed only after its workers stop.
`src/core/project_status.py` derives the list status from names and dates only.
See [ADR 011](decisions/011-central-project-list.md) (Portuguese).

## Backup flow

```text
configuration and selection
        ↓
project/version detection
        ↓
read-only plan and preview
        ↓
explicit confirmation
        ↓
temporary ZIP creation and validation
        ↓
publish current backup to ATU
        ↓
archive the previous version in HIS when required
        ↓
optional wait for OneDrive sync (GUI)
        ↓
summary, log, and temporary cleanup
```

`ATU` holds the current backup per technical identity and `HIS` keeps previous
versions. `IEDS-BACKUP-INFO.txt` records source metadata and SHA256 hashes.
Integrity conflicts must not be silently overwritten. History cleanup requires
a preview, selection, and confirmation.

## OneDrive sync verification

When `verify_onedrive_sync` is enabled, the GUI follows only the files the batch
created or changed in `ATU` and `HIS`. `backup_worker.py` compares the folders
before and after execution, and `onedrive_sync.py` reads each file's state
through the Windows Cloud Files API, without login, internet access, elevation,
or reading file contents. `onedrive_sync_worker.py` waits outside the GUI thread.

The wait can be stopped without affecting backups already written. A local read
cannot tell a queued file from one blocked by a OneDrive error; both appear as
pending. See
[ADR 010](decisions/010-onedrive-sync-verification-local-read.md).

## Dependency rule

The GUI and CLI may depend on configuration and core services. The core must
not depend on Qt widgets. Project adapters implement the common core contract;
shared rules must not be copied into each adapter.

See [`ARQUITETURA.md`](ARQUITETURA.md) for the canonical detailed description,
including identity, storage, recovery, and evolution rules.
