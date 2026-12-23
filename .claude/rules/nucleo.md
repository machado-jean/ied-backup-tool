---
paths:
  - "src/core/**/*.py"
  - "src/config/**/*.py"
  - "src/main.py"
---

# Núcleo e configuração

Fontes: `AGENTS.md` (invariantes), `docs/ARQUITETURA.md` (fluxos) e
`docs/decisions/` (motivos).

- `src/core/` não importa PySide6 nem `src/gui/`.
- Planejar é somente leitura; só o executor grava. Plano que não autoriza
  escrita não tem efeito colateral.
- O ZIP é criado e validado antes de tocar em `ATU` ou `HIS`. Falha preserva a
  última cópia válida ou leva o parcial para `IED-QUARENTENA`.
- Projeto é o texto antes do primeiro `_`. O backup atual é um por projeto e
  família de software; outra família exige escolha do usuário.
- SHA256 divergente na mesma identidade técnica bloqueia, nunca sobrescreve.
- `project_status.py` usa só nomes e datas: abrir um arquivo que está só na
  nuvem o baixaria.
- A configuração tem dois formatos com o mesmo `AppConfig`: lista central
  (`project_store.py`) e `config.json` local (`config_manager.py`). Mudança de
  campo cobre os dois e lê arquivos antigos.
- Cadastro e preferências são gravados com `write_json_atomic`, para uma queda no
  meio não corromper o arquivo.
- Mudança em nome, identidade, `ATU`/`HIS`, ZIP ou metadados pede teste de
  compatibilidade e de recuperação.

## Tipos de IED (`src/core/project_types/`)

- Um módulo por família, registrado em `registry.py`, com o contrato de
  `base.py`. Regras em `docs/LOGICA_IDENTIFICACAO_IEDS.md` e no par em inglês.
- Tipo novo exige amostra limpa ou descrição confiável que prove detecção,
  versão e arquivos incluídos. Sem isso, não implementar.
