# Example Files

This folder contains artificial files for public documentation screenshots and
manual testing. They do not contain real engineering data.

## Folders

- `sample-workspace/`: source files that simulate supported IED project backups.
- `ge-workspace/SE-AAA/`: GE Multilin / EnerVista UR environment sample.
- `sample-storage/ATU/`: sample current-backup folder.
- `sample-storage/HIS/`: sample history folder with old ZIPs for `Limpeza HIS`.

`sample-workspace/` intentionally does not include `config.json`. This keeps the
first GUI test close to a real first run: the application starts without stored
settings and the user must fill `Configurações`.

## Suggested GUI Test

Run the application against the sample workspace:

```powershell
.\.venv\Scripts\python.exe -m src.gui.app --project-dir ".\docs\examples\sample-workspace"
```

In `Configurações`, use:

```text
Nome: NOME
Sobrenome: SOBRENOME
Pasta ATU: docs\examples\sample-storage\ATU
Pasta HIS: docs\examples\sample-storage\HIS
```

Then select the desired IED types and the `TAF` stage. For INGETEAM examples,
use software version `5.5.4`.

Run the GE Multilin example against the folder named after the substation:

```powershell
.\.venv\Scripts\python.exe -m src.gui.app --project-dir ".\docs\examples\ge-workspace\SE-AAA"
```

The application reads the `GE-IED-*` folders and includes only files with
`.urs`, `.urk`, `.cid`, and `.icd`; non-IED folders or files are ignored.

These files are intended for preview and screenshot generation. Avoid using
them as technical reference for real vendor file formats.

## Reproducible Screenshots

Documentation screenshots use a temporary sanitized project list, created by the
script from these examples in a new folder. Regenerate every image with:

```powershell
.\.venv\Scripts\python.exe -m scripts.capture_documentation_screenshots `
  --demo-dir "C:\Users\Public\IED-Demo" `
  --output-dir ".\docs\images"
```

The generator captures the real Qt widgets in Portuguese and English, including
dark/light themes, project list, project form, startup instructions, and controlled `HIS` cleanup.
Delete the demo folder afterwards. Do not capture a personal desktop or a workspace path containing a real user,
customer, project, or company name.
