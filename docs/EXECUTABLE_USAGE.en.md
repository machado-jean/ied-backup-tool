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

![Project list](images/en-project-list.png)

![Main window](images/en-main-window-preview.png)

Light and dark themes preserve the same geometry and functions:

![Dark theme](images/pt-main-window-preview.png)

![Light theme](images/pt-main-window-light.png)

Settings keep collaborator and `ATU`/`HIS` paths in local `config.json`:

![Settings](images/pt-settings-window.png)

`HIS` cleanup shows candidate age, size, and reason. Only checked and confirmed
items are removed:

![Controlled HIS cleanup](images/pt-history-cleanup.png)

## Project List

Starting with v2.0.0, a single executable serves every project. It can stay in
any folder of yours and needs no administrator permission. Avoid `Program
Files`, which requires an administrator to install and update.

- **New project:** choose the project folder, the name, and the `ATU` and `HIS`
  folders. If the folder already has a `config.json`, its settings are reused.
- **Find existing:** searches for `config.json` on the whole computer or in one
  folder, and lists the results so you can choose what to register.
- **Open** (or double-click): opens the project in another window. Close that
  window to return to the list.
- **Status:** hover over the dot to see the reason.
  - Green: `ATU` has the latest backup of each project.
  - Yellow: a file in the project folder is newer than the backup in `ATU` or has
    no backup yet, or no file of the selected types was found.
  - Blue: the backup in `ATU` is newer than the file in the project folder, for
    example because someone else made the backup. Update the folder on this PC from
    the `ATU` backup before continuing. The app does not copy anything by itself.
  - Red: the project folder, `ATU`, or `HIS` was not found, or the configuration
    is incomplete.
  - Gray: check in progress.
- **All, Up to date, Pending, ATU newer, With problems, and Inactive:** show how
  many projects are in each group and filter the list.
- **Last backup:** date of the newest ZIP of the project in the `ATU` folder.
- **Folder, ATU, and HIS:** open the matching folder in File Explorer. The path
  and status reason of the selected project are shown below the list.
- **Duplicate:** creates a project with the settings of another one.
- **Deactivate:** keeps the registration of a finished project, with its folder, `ATU`,
  `HIS`, and settings. The app stops checking its folders, and it appears with a gray
  name, at the end of the status order and in the **Inactive** filter. The shortcuts
  and the **Open** button still work. To bring it back, click **Reactivate**.
- **Remove from list:** deletes only the registration and its settings. The
  project files, `ATU`, and `HIS` are not changed.
- **Your details:** first and last name used in every project.

The search needs no administrator rights: it reads only folders your user can
already open and skips the Windows and program folders. On the whole computer,
only local disks are searched; for network or USB drives, use `In a folder`. A
`config.json` that exists only in the cloud is skipped unless an IED Backup
Manager executable is in the same folder, to avoid needless downloads.

When a project is created, its IED types are selected from the files found in the
folder. Check the selection when you open the project.

If a registered folder has an old IED Backup Manager executable, the app suggests
moving it to the Recycle Bin. Nothing is selected beforehand, and only the files you
select are moved. To review them later, use **Find existing > Old executables...**.
In a shared folder, first check whether someone else still uses the file.

Statuses are checked when the app opens, when you return to the list, and every 2
minutes while it is open. To check right away, use **Refresh** or F5. The time of the
last check is shown to the right of the filters.

Click the `Status`, `Project`, or `Last backup` title to sort: the first click is
ascending, the second is descending, and the third returns to the default order. One
column sorts at a time. The default order starts with the projects with problems,
followed by ATU newer, pending, up to date, and inactive, alphabetically in each
group.
Projects without the information stay at the end, and the choice is remembered.

The status compares names and dates without opening the files. The preview remains
the complete check, including SHA256 conflicts.

One project is open at a time, and its window cannot be closed during a backup.
Check the project, `ATU`, and `HIS` in the confirmation.

Registrations are stored in `%LOCALAPPDATA%\IED Backup Manager\`:
`settings.json` with name, language, and theme, and one file per project in
`projects`. Imported `config.json` files are kept unchanged and are no longer
used by the list.

If there is a `config.json` next to the executable, the app opens that folder
directly, as in earlier versions. Use the `Projects` button to go to the list.
To always open the list, use a copy of the executable outside those folders.

## 1. Expected Folder Structure

This structure applies to the original mode, with `config.json` next to the
executable. With the [project list](#project-list), the executable does not need to be in
the project folder.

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
version exists, the `Update now` button is shown in the lower-left corner. It downloads the new
executable, checks the SHA256 published on GitHub, replaces the file, and reopens the
app. The footer then says that the app was updated and restarted, with the installed
version. If anything fails, the current version is kept and the download page opens in
the browser. `What's new?` opens the specific release page.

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

With the project list, only one executable has to be replaced and the
registrations are kept. From version 2.0.0 on, click `Update now`. No administrator is
needed if you can write to the folder of the executable. The update does not start
during a backup, and antivirus or company policy may block it.

To come from an earlier version, or if the update fails, close the app and replace the
old executable with the new one. Existing `config.json`, `ATU`, and `HIS` folders can
remain in place.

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
the next startup checks the log and Windows events 1000 and 1002 of that process
by itself, and shows a notice only when it finds an error. This does not require
UAC, and no information is sent. Clean or handled markers are removed
immediately; other markers expire after 30 days and are limited to 20 per
executable path.
