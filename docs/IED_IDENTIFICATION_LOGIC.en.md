# IED Type Identification Logic

[Português](LOGICA_IDENTIFICACAO_IEDS.md) | [English](IED_IDENTIFICATION_LOGIC.en.md)

This document explains how IED Backup Manager identifies each backup type,
selects files for the ZIP, and determines the software/version used in the final
backup name.

## General Rule

For most IED types, the project, SE, ETD, bay, or equipment is identified by the
text before the first underscore `"_"`.
Spaces in that text are converted to hyphens: `SE CCC` becomes `SE-CCC`.

```text
SE-AAA_GENERIC-COMMENT_20260622_1350.dz5 -> Project: SE-AAA
ETD-BBB_OTHER-COMMENT.rdb                -> Project: ETD-BBB
```

Everything after the first underscore is treated as a comment and is not part of
the technical backup key.

For every project type, the timestamp used in the ZIP name is the newest
modification time among all files actually included in that backup. Single-file
types keep using their main file timestamp; for companion or multi-file types,
editing any included file advances the backup timestamp.

## Siemens DIGSI

- Main file: `.dz5`.
- Version is detected automatically from internal `.dp4v###` or `.dp5v###`
  markers.
- Examples: `.dp5v100` becomes `DIGSI5-V10.00`; `.dp5v75` becomes
  `DIGSI5-V7.50`.

Manual version: no.

## SEL QuickSet / Architect

- Main file: `.rdb`.
- Optional companion files from the same project: `.scd` or `.selaprj`. The
  comment after the first `_` does not need to match: `SE-AAA_COMMENT.rdb`
  accepts `SE-AAA.scd` or `SE-AAA_OTHER.scd`.
- A companion with the same base name as an `.rdb` always belongs to that
  `.rdb`. Other companions of the project join only the newest `.rdb`, so the
  same file does not advance the timestamp of earlier backups.
- The backup timestamp is the newest modification time among the `.rdb` and
  every companion file actually included in the ZIP.
- QuickSet version is read from the `.rdb`.
- Architect version is read from `.scd` or `.selaprj` when present.

If an old SEL file does not contain the QuickSet version, the app may request a
manual version.

## ABB PCM600

- Main files: `.pcmp` or `.apcmp`.
- The package is inspected as a compressed file.
- Version is read from `ProjectDataServer%versions.ini`, using
  `ProductName` and `ProductVersion`.

Manual version: no.

## INGETEAM INGESYS

- Main files: `.efsPro` or `.ITPro2`.
- Version is not determined automatically.
- The user enters the INGETEAM/INGESYS software version in use.
- The value is saved in `config.json`.

This is intentional because these formats can contain imported/newer component
markers even when the project was worked on with an older software version.

Manual version: yes.

## GE Multilin / EnerVista UR

GE is a special case. The backup represents an SE/application environment with
IED subfolders, not a single root file.

Rules:

- the project is the SE/application folder name;
- a direct child folder is considered a GE IED folder when it contains `.urs` or
  `.urk`;
- top-level `.ENV` is included when present, but is not required;
- `.ENV` alone is not enough to characterize a valid GE backup;
- inside selected IED folders, only `.urs`, `.urk`, `.cid`, and `.icd` are
  included.

Version selection:

1. The app searches IED/application versions in `.urs/.urk` headers.
2. It also searches the `UR Setup` software version in `.cid/.icd` files when
   present.
3. The highest version found across these sources is used in the ZIP name.
4. Per-IED versions remain recorded in `IEDS-BACKUP-INFO.txt`.

Extraction method:

- the app reads the first line of `.urs` and `.urk` files;
- when the line follows `HEADER,GEMULTILIN,...` or `HEADER,GEVERNOVA,...`, the
  fifth field is treated as the IED/application version;
- three-digit numeric values are normalized to dotted versions: `780` becomes
  `7.80`, `870` becomes `8.70`;
- in `.cid/.icd`, headers such as `Created by GE Digital Energy UR Setup 8.61`
  or `Created by Multilin UR Setup 8.71` also enter the comparison;
- when multiple IEDs or software versions exist in the same environment folder,
  the highest detected value is used in the ZIP name.

## IED-PACK

When multiple IED types are selected and more than one real type is found for
the same project, the app creates an `IED-PACK`.

Rules:

- if only one real type is found, the individual type name is used;
- if two or more real types are found for the same project, the backup uses
  `IED-PACK`;
- the ZIP includes `IEDS-BACKUP-INFO.txt` with detected software versions for
  each included type.

## Current Backup Identity

The current-backup key uses `SOFTWARE_FAMILY + PROJECT`; the complete version
remains in the historical identity `SOFTWARE + PROJECT + TIMESTAMP`. Therefore,
a version upgrade replaces the current backup from the same family without
losing the archived version traceability.

Currently recognized families are `DIGSI4`, `DIGSI5`, `QUICKSET`, `PCM600`, `INGESYS`,
`GE-MULTILIN`, and `IED-PACK`.

Individual backups from different families may represent complementary parts
of the same project or alternative developments. On the first such occurrence,
the user must choose whether to keep both or replace the existing backup. The
known composition of an `IED-PACK` allows the app to archive automatically only
the individual backups covered by that package.

## When to Update This Document

Update this document whenever a new vendor/software is added, version detection
changes, a type starts requiring manual version input, or real cases change the
interpretation of a format.
