# IED Backup Manager - Executable Usage

[Português](USO_EXECUTAVEL.md) | [English](EXECUTABLE_USAGE.en.md)

This guide explains how to use `IED_Backup_Manager.exe` to generate standardized
IED project backups.

For visual guidance, see [README.en.md](../README.en.md) and
[HELP.en.md](HELP.en.md). For project-type rules, see
[IED_IDENTIFICATION_LOGIC.en.md](IED_IDENTIFICATION_LOGIC.en.md).

## Quick Interface Tour

The main window combines the preview summary, detected source files, project
types, stage, and execution controls. Preview is read-only: no backup is created
or moved until the user confirms execution.

![Main window](images/en-main-window-preview.png)

Light and dark themes preserve the same geometry and functions:

![Dark theme](images/pt-main-window-preview.png)

![Light theme](images/pt-main-window-light.png)

Settings keep collaborator and `ATU`/`HIS` paths in local `config.json`:

![Settings](images/pt-settings-window.png)

`HIS` cleanup shows candidate age, size, and reason. Only checked and confirmed
items are removed:

![Controlled HIS cleanup](images/pt-history-cleanup.png)

## 1. Expected Folder Structure

The executable must be placed in the project folder that will be processed.

```text
Project folder/
|-- IED_Backup_Manager.exe
|-- config.json
|-- project working files
```

The app processes the folder where the executable is located. A legacy `BKPs`
folder is not required.

## 2. First Run

On first run, the startup instructions explain the recommended folder structure
and naming rules. You can switch languages in that window and mark `Do not show
again`.

Then configure:

- first name and last name;
- `ATU` folder;
- `HIS` folder;
- language;
- selected IED types.

The app validates that `ATU` and `HIS` exist, are different folders, and are not
unsafe nested paths.

## 3. Update Notice

At startup, the application checks the latest public GitHub release. If a newer
version exists, a clickable notice is shown in the lower-left corner. The main
link downloads the executable, while `What's new?` opens the specific release
page.

The app does not replace itself automatically.

## 4. IED Types and Stage

Select at least one IED type before generating backups. The selected types are
saved in `config.json`.

On first use, the interface follows the Windows light/dark theme. Use the
moon/sun button next to the language button to switch immediately. After the
first manual change, `light` or `dark` is saved as `theme` in `config.json`.

Select the delivery stage. The stage is part of the generated ZIP name. Returning
to an earlier stage is allowed for long projects that need rework.

For GE Multilin / EnerVista UR, the app treats the selected folder as the
SE/application environment. Direct child folders containing `.urs` or `.urk` are
included as GE IED folders, with `.urs`, `.urk`, `.cid`, and `.icd` files. The
ZIP prefix uses the highest version found between `GEMULTILIN`/`GEVERNOVA`
headers in `.urs/.urk` and `GE Digital Energy UR Setup` / `Multilin UR Setup`
headers in `.cid/.icd`. Per-IED details remain available in
`IEDS-BACKUP-INFO.txt`.

## 5. Preview and Execution

Before generating backups, review the batch preview:

```text
Action | File | Project | Version | Date/Time | Destination
```

Click `Generate backups` only after the preview is correct. During execution,
the progress dialog shows the current file and byte progress.

In large folders, the preview is calculated in the background. While scanning is
in progress, the preview area shows `Processing files...` and `Generate backups`
remains disabled.

If cancellation is requested during ZIP staging, the staged ZIP is discarded and
is not copied to `ATU`/`HIS`.

### Verify OneDrive sync

When `ATU` and `HIS` live inside OneDrive, `Verify OneDrive sync` keeps the
batch from ending before the copy reaches the cloud. It is checked by default;
if you uncheck it, the choice is saved in `config.json`. If `ATU` or `HIS` is
outside OneDrive, the option is disabled and its tooltip names the folder.

With the option checked:

- only files the batch created or moved in `ATU` and `HIS` are checked; the
  project folder and older backups are not;
- after writing the backups, the app waits until those files are synced (green
  OneDrive icon);
- if any file is still not synced after 1 minute, the app lists them and asks
  whether to keep waiting;
- `Stop waiting` ends only the wait: backups already written are kept, and the
  summary warns that sync is pending, with an `Open ATU` button to check the
  folder.

The check is local and read-only: the app reads the state OneDrive reports to
Windows, with no sign-in and no internet access. It cannot tell a file still
queued for upload from one blocked by a OneDrive error; both show as pending.

### Project identification in source filenames

For file-based project types, the project identifier is the text before the
first underscore `"_"`. Spaces inside that text are collapsed and converted to
hyphens:

```text
SE CCC_20260916_0800.dz5        -> Project: SE-CCC
SE   CCC_REVISION_FINAL.dz5     -> Project: SE-CCC
SE-CCC_20260916_0800.dz5        -> Project: SE-CCC
SE_CCC_20260916_0800.dz5        -> Project: SE
```

The underscore remains the identifier delimiter. Everything after the first
underscore is treated as a user comment and does not become part of the project
identifier.

## 6. Storage Behavior

- `ATU` keeps the newest current backup for each software family and project.
- `HIS` keeps historical backups.
- Existing current backups are archived to `HIS` when replaced.
- Suspicious partial files from rare failures can be moved to `IED-QUARENTENA`.

A software-version change within the same family replaces the previous current
backup automatically; the complete versions remain visible in the filenames
and historical identities.

If an individual backup for the same project already exists under another
software family, the preview shows `Decision required`. Before execution, the
application explains three choices:

- `Keep both`: treat the backups as complementary work and keep both in `ATU`.
- `Replace existing`: treat the new backup as a new development, move the other
  individual backup to `HIS`, and require a second confirmation.
- `Cancel`: create, move, or modify nothing.

An `IED-PACK` automatically replaces only individual backups for the families
included in the package. An individual backup cannot replace an existing
`IED-PACK`; regenerate the grouped package with the intended project types.

![Cross-software decision](images/pt-software-choice.png)

## 7. HIS Cleanup

Use `HIS cleanup` to review cleanup candidates. Retention `0` disables automatic
post-backup candidate checks. Deletion always requires manual row selection and
confirmation.

## 8. Updating the Executable

The distributed executable keeps the stable name:

```text
IED_Backup_Manager.exe
```

Replace the old executable with the new one. Existing `config.json`, `ATU`, and
`HIS` folders can remain in place.

The update check validates HTTPS with certificates trusted by Windows. This
includes public roots and corporate roots correctly installed by IT; security
validation is not disabled. If the notice does not appear, follow
`docs/DIAGNOSTIC_COLLECTION.en.md` and send the ZIP to the support contact.

If the app closes by itself or freezes during startup, check the daily log under:

```text
%LOCALAPPDATA%\IED Backup Manager\logs\
```

Send the log from the day of the failure after removing sensitive information if
needed.

Each execution uses its own marker with UUID, PID, process start time, and path,
so simultaneous copies or copies opened from different folders do not overwrite
one another. If a same-path session disappears without recording a normal exit,
the next startup shows its location and may request permission to query only
Windows events 1000/1001 near that time. This does not require UAC, and no
information is sent automatically. Clean or handled markers are removed
immediately; other markers expire after 30 days and are limited to 20 per
executable path.
