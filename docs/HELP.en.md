# IED Backup Manager - Help

[Português](HELP.md) | [English](HELP.en.md)

This document summarizes the operational use of IED Backup Manager with generic
public examples.

For detailed project-type rules, see
[IED_IDENTIFICATION_LOGIC.en.md](IED_IDENTIFICATION_LOGIC.en.md).

## Goal

IED Backup Manager standardizes IED project backups. It identifies working files
in the local folder, creates ZIPs with consistent names, keeps the current backup
in `ATU`, and archives previous backups in `HIS`.

## Interface

The batch preview shows actions, detected projects and versions, timestamps,
destinations, and a summary before any file is changed:

![Main window preview](images/en-main-window-preview.png)

Light and dark themes keep the same layout and controls:

![Dark theme](images/pt-main-window-preview.png)

![Light theme](images/pt-main-window-light.png)

Local settings keep collaborator and storage paths together:

![Settings window](images/pt-settings-window.png)

Controlled `HIS` cleanup lists candidates and never deletes without explicit
selection and confirmation:

![Controlled HIS cleanup](images/pt-history-cleanup.png)

## Recommended Structure

The executable must stay inside the folder that contains the substation,
application, bay, or equipment working files.

```text
Local folder/
+-- SE, ETD, bay, or equipment folder/
    +-- IED_Backup_Manager.exe
    +-- config.json
    +-- SE-AAA_GENERIC-COMMENT_20260622_1350.dz5
    +-- ETD-BBB_OTHER-COMMENT.rdb
    +-- ETD-BBB_OTHER-COMMENT.scd
    +-- VAO-ZZZ_GENERIC-COMMENT_20260619_1230.pcmp
    +-- GE-IED-A/
    |   +-- GE-IED-A.urs
    |   +-- GE-IED-A.cid
    +-- other working files
```

The app processes the folder where the executable is located. `ATU` and `HIS`
can be configured in another location.

## Naming Rules

- The SE, ETD, bay, or equipment name must come before the first underscore
  `"_"`.
- Spaces in that text are automatically converted to hyphens; for example,
  `SE CCC` is identified as `SE-CCC`.
- Everything after the first underscore is treated as a user comment.
- Always check the `Project` column in the batch preview before generating
  backups.

Avoid names such as:

```text
SE_AAA_20260622_1350.dz5
CLIENT_SE-AAA_20260622_1350.dz5
DEV_SE-AAA_20260622_1350.dz5
```

## Supported Types

| Type | Input | Version used in ZIP |
| --- | --- | --- |
| Siemens DIGSI | `.dz5` | Detected from the package, producing `DIGSI4-Vx.xx` or `DIGSI5-Vx.xx`. |
| SEL QuickSet / Architect | `.rdb`, optional `.scd` or `.selaprj` | QuickSet and Architect when found. |
| ABB PCM600 | `.pcmp`, `.apcmp` | Internal `ProjectDataServer%versions.ini`. |
| INGETEAM INGESYS | `.efsPro`, `.ITPro2` | Manually entered and saved in `config.json`. |
| GE Multilin / EnerVista UR | folders with `.urs` or `.urk`; optional `.ENV` | Highest version found between `GEMULTILIN`/`GEVERNOVA` headers in `.urs/.urk` and `UR Setup` headers in `.cid/.icd`. |

## Basic Flow

1. Put the executable in the working-files folder.
2. Open the application.
3. Configure first name, last name, `ATU`, `HIS`, language, and IED types.
4. Select the stage.
5. Check the batch preview.
6. Click `Generate backups`.
7. Wait for completion or cancel before the next file starts. With
   `Verify OneDrive sync` checked, the app also waits for the batch files in
   `ATU` and `HIS` to sync.
8. Use `HIS cleanup` when old historical backups should be reviewed.

## Interface Theme

On first launch, the application follows the Windows light or dark theme. The
moon/sun button beside the language selector switches themes without changing
the interface proportions. After the first manual change, `light` or `dark` is
saved in `config.json` and restored on future launches.

## Batch Preview

The preview shows:

- `Action`: what will happen.
- `File`: identified main file.
- `Project`: technical project key.
- `Version`: detected software/version.
- `Date/Time`: timestamp used in the final ZIP name.
- `Destination`: compact destination such as `ATU\file.zip` or `HIS\file.zip`.

If `SHA conflict` appears, execution is blocked because a backup with the same
technical identity has different source-file content.

If `Decision required` appears, an individual backup for the same project
already exists under another software family. When generating, choose:

- `Keep both` for complementary development;
- `Replace existing` to move the previous backup to `HIS` after a second
  confirmation;
- `Cancel` to leave every file unchanged.

Version-only changes within the same family automatically replace the previous
backup. An `IED-PACK` replaces only individual backups from the families in its
composition. If an `IED-PACK` already exists, regenerate the grouped package
instead of replacing it with an individual backup.

![Cross-software decision](images/pt-software-choice.png)

## Expected Outputs

```text
DIGSI5-V10.00_SE-AAA_2026-06-22_13h50_FIRST LAST_TAF.zip
QUICKSET-V7.5.3.10-ARCHITECT-V2.4.2.34_ETD-BBB_2026-06-12_03h50_FIRST LAST_TAF.zip
IED-PACK_ETD-BBB_2026-06-12_03h50_FIRST LAST_TAF.zip
GE-MULTILIN-V8.71_SE-AAA_2026-07-12_11h00_FIRST LAST_TAF.zip
```

## ZIP Metadata

Every generated ZIP includes `IEDS-BACKUP-INFO.txt` with backup name, project,
software, timestamp, collaborator, stage, included files, file sizes, and SHA256
hashes.

## HIS Cleanup

Use `HIS cleanup` to review old historical backups.

Default rule:

- retention is `30` days;
- retention `0` disables post-backup candidate checks;
- the newest backup for each `SOFTWARE + PROJECT + STAGE` is always preserved;
- deletion requires selecting rows and confirming manually.

## Known Limitations

- Large files can take time to compress and copy.
- OneDrive, SharePoint, or similar synced folders may delay or lock files.
  When ATU or HIS is in one of them, the "Synced folder detected" warning
  appears when you click **Generate backups**, not when you save the settings.
- Files opened in engineering tools may be locked by Windows.
- The project is always identified by the text before the first underscore.
- Old ZIPs without `IEDS-BACKUP-INFO.txt` remain compatible, but do not provide
  SHA256 metadata for comparison.
- Rare copy/publication failures may move suspicious files to `IED-QUARENTENA`
  for manual review.

## Troubleshooting

### The executable takes time to open

The Windows `.exe` may take a few seconds to extract and prepare the application.
The splash screen indicates that loading is in progress.

### The app closed by itself or froze during startup

Check the daily log under:

```text
%LOCALAPPDATA%\IED Backup Manager\logs\
```

The file name uses this format:

```text
ied-backup-manager-YYYY-MM-DD.log
```

This log records startup, configuration loading, preview scanning, backup
execution, failures, and unhandled exceptions. When reporting a problem, send
the log from the day of the failure after removing sensitive information if
needed.

The application keeps a separate marker for each session. UUID, PID, process
start time, and executable path distinguish copies running at the same time. An
active instance or a copy running from another path does not trigger an alert in
the current copy. If a same-path session disappears without recording a normal
exit, the next startup also shows its location and asks for consent before
querying the Windows Application log. When authorized, only events 1000/1001
near that time and matching the executable are copied into the local log. The
query does not require UAC, does not access dumps, and does not upload data.
Answering `No` prevents the query and dismisses that incident.

Clean and handled markers are removed immediately. Other pending markers expire
after 30 days and are limited to 20 per executable path. The daily log remains a
single file, with each line identifying its session UUID and PID.

### The new-version notice does not appear

The check uses certificates trusted by Windows and keeps HTTPS validation
enabled. If the corporate network inspects HTTPS traffic, its root certificate
must be installed as trusted in Windows by the IT team. For diagnosis, run
`COLETAR_DIAGNOSTICO.cmd` beside `Collect-Diagnostics.ps1` and send the generated
ZIP directly to the support contact.

### The app does not open in a synced folder

Try copying the executable to a local, non-synced folder. If it opens normally,
the likely cause is sync, pending cloud activity, or folder permissions.

### The project was identified incorrectly

Check the `Project` column. Rename the file so the SE, ETD, bay, or equipment
name comes before the first underscore `"_"`.

## Privacy

Do not publish real backups, local `config.json`, internal company paths, real
collaborator names, IP addresses, credentials, or operational engineering data.

## License

Copyright (c) 2026 Jean Carlos Machado.

IED Backup Manager is available for free, non-commercial use according to the
project license:

```text
https://github.com/machado-jean/ied-backup-tool
```
