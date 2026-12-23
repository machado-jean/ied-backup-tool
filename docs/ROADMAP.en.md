# Improvement Roadmap

[Português](PLANO_MELHORIAS.md) | [English](ROADMAP.en.md)

This document records implemented milestones, the active roadmap, and paused or
discarded decisions.

## Active Roadmap

| Estimated version | Milestone | Expected scope |
| --- | --- | --- |
| `v1.20.0` | New IED types | Add new vendors/software only when clean/sanitized samples and reliable identification, version, and included-file rules are available. |

## Implemented History

| Version | Milestone | Main deliveries |
| --- | --- | --- |
| `v2.0.2` | List and notices | Column sorting, inactive projects that are not checked, synced-folder notice once per project or with a file above 100 MB, failure notice only when one happened, and restart after an update without a false alarm. |
| `v2.0.1` | Safer writes | Refuses the ZIP when its source changes after the preview, retries short Windows locks, protects `ATU` on partial failures, and keeps a recovery copy of registrations. |
| `v2.0.0` | Central project list | One executable for several projects, with central settings and no administrator rights, import of existing `config.json` files, color status with periodic checks, in-app executable update, and a renewed interface. |
| `v1.19.0` | OneDrive sync verification | At the end of a batch, waits for the files written to ATU and HIS to sync with OneDrive, through local reads and without sign-in; warns after 1 minute and offers to open ATU when sync is pending; groups SEL companions from the same project with different comments; shows the synced-folder warning only when generating backups. |
| `v1.18.2` | Related-file timestamps and visual polish | Uses the newest modification time among every file included in a backup, fixes the HIS Cleanup retention selector, and simplifies download badges. |
| `v1.18.0` | Family identity and cross-software choice | Treats version-only changes as updates to the same current backup; requires an explicit choice when the same project appears under another family; uses `IED-PACK` composition to archive only covered individual backups. |
| `v1.0.0` | Initial functional version | Consolidated backup flow, standardized ZIP generation, and `ATU`/`HIS` organization. |
| `v1.5.0` | Metadata in every ZIP | `IEDS-BACKUP-INFO.txt` with backup, project, software, stage, included files, size, and dates. |
| `v1.6.0` | Advanced integrity | SHA256 comparison, `SHA conflict`, and execution blocking while conflicts exist. |
| `v1.8.0` | Worker thread and cancellation | Responsive GUI during large backups and controlled cancellation. |
| `v1.9.0` | Public help | Operational help, usage docs, troubleshooting, privacy guidance, and metadata examples. |
| `v1.10.0` | Update check | Public GitHub release check and clickable update notice. |
| `v1.11.0` | Structural refactor | Smaller GUI/core modules, planner, executor, metadata, duplicate handling, and tests. |
| `v1.12.0` | Operational quarantine | `IED-QUARENTENA` for rare partial/suspicious files after copy/archive failures. |
| `v1.13.0` | Controlled HIS cleanup | Retention policy, cleanup preview, and manual deletion confirmation. |
| `v1.14.0` | Public visual documentation | Screenshots, sanitized examples, contribution guidance, templates, and roadmap cleanup. |
| `v1.15.0` | GE Multilin / EnerVista UR | GE folder-based adapter, optional `.ENV`, IED subfolders, preserved paths, and GE metadata. |
| `v1.15.1` | Identification logic documentation | Public documentation for project-type detection, included files, automatic/manual versions, special INGETEAM and GE cases, and `IED-PACK`. |
| `v1.16.0` | Bilingual documentation and language-aware Help | Separate Portuguese/English public files, GitHub language switch links, and `Ajuda` / `Help` opening the document that matches the active UI language. |
| `v1.16.1` | GE ZIP version correction | GE prefixes now use the highest IED/application `GEMULTILIN` version from `.urs/.urk` headers; `GE UR Setup` from `.cid/.icd` remains development metadata only. |
| `v1.16.2` | GE Vernova / UR Setup compatibility | GE prefixes now accept `GEVERNOVA` headers in `.urs/.urk` and also compare `GE Digital Energy UR Setup` / `Multilin UR Setup` versions in `.cid/.icd`, using the highest detected version. |
| `v1.16.3` | Diagnostics and background preview | Preserves source modified time inside ZIPs, adds daily logs under `%LOCALAPPDATA%`, captures unhandled exceptions, and runs batch preview in a worker to reduce freezes in large folders. |
| `v1.17.0` | Naming policy and real-usage polish | New ZIP filename format with readable date/time and `FIRST LAST`, separate first/last name fields, assisted detection and renaming of old backups, translation review, and startup ordering fixed so instructions appear before legacy-rename prompts. |
| `v1.17.1` | Stability, diagnostics, and publishing | Fixes Qt worker lifecycle, records normal exits, detects interrupted sessions, offers consent-based filtered Windows event collection, adds `What's new?` to update notices, and integrates hashes, CI, and validated GitHub release publishing. |
| `v1.17.2` | Themes and publication confirmation | Adds persistent light/dark themes, keeps interface geometry consistent while improving contrast and borders, and strengthens the publisher with a verification report, mandatory tag CI, and final human confirmation before creating the GitHub Release. |
| `v1.17.3` | Concurrent diagnostics and SE normalization | Replaces the shared marker with per-session files containing UUID, PID, process creation time, and executable path; prevents false alerts between simultaneous instances, adds automatic marker retention, and converts spaces in project identifiers to hyphens (`SE CCC` → `SE-CCC`). |

## Paused or Discarded Items

| Item | Decision | Reason |
| --- | --- | --- |
| Operational reports | Paused/discarded for now | Could add noise to the main workflow and is not a current operational need. |
| External `.sha256` files | Paused/discarded for now | Internal source-file SHA256 metadata fits the current scope better. |
| Code signing | Paused | Can reduce SmartScreen warnings, but requires certificate cost, management, and distribution decisions. |
| Automatic packaging on every change | Outside normal flow | Executables should be generated only after validation and explicit release request. |

## New IED Type Criteria

To add a new vendor/software type, the project needs at least one of:

- a public, artificial, clean, or sanitized file;
- a backup generated from an empty vendor-software project;
- a reliable description of where to extract the version;
- clear main-extension and companion-file rules.
