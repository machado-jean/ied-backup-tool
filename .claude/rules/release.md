---
paths:
  - "scripts/*.ps1"
  - "src/version.py"
  - ".github/workflows/**"
  - "docs/RELEASE.md"
---

# Release

Procedimento canônico: `docs/RELEASE.md`. Motivos: ADR 009 e ADR 012.

- Beta local, teste real do usuário e só então a versão final. Beta não vai para
  o GitHub.
- `scripts/release.ps1` apaga `dist/` e `build/`: avisar se houver beta em uso.
- O nome do asset é sempre `IED_Backup_Manager.exe`: a atualização pelo próprio
  programa depende dele e do SHA256 publicado.
- O pacote é gerado antes do Pull Request e precisa corresponder ao código que
  entra em `master`. Mudança em `src/` ou `assets/` depois do pacote exige gerar
  de novo.
- Quem publica é o usuário, com `PUBLISH_RELEASE.ps1`. Depois, conferir assets e
  hashes e registrar em `docs/ESTADO_ATUAL.md` e no par em inglês.
