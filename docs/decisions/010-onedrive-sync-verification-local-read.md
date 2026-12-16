# ADR 010 — Verificação de sincronismo do OneDrive por leitura local

- Estado: Aceita
- Data: 2026-12-16
- Responsável: mantenedor do projeto
- Substitui: nenhuma
- Substituída por: nenhuma

## Contexto

Quando `ATU` e `HIS` ficam dentro do OneDrive, um lote gravado localmente só
está protegido depois que o cliente do OneDrive envia os arquivos. O usuário
precisava saber, ao final do lote, se os backups recém-gravados já tinham
subido, sem login, sem permissão de administrador e sem nova dependência.

Fatos observados no Windows 11 com o cliente OneDrive:

- o estado de cada arquivo é exposto pela Cloud Files API
  (`CfGetPlaceholderStateFromAttributeTag`), a partir dos atributos e da tag
  de reparse lidos com `GetFileInformationByHandleEx`;
- por padrão, o Windows oculta os placeholders de processos comuns; é
  necessário `RtlSetThreadPlaceholderCompatibilityMode` com
  `PHCM_EXPOSE_PLACEHOLDERS` para ler o estado real;
- um arquivo em upload aparece sem placeholder (estado `0`) e passa a
  `PLACEHOLDER | IN_SYNC` quando o envio termina;
- a leitura funciona como usuário comum, com integridade média.

## Opções consideradas

- **Microsoft Graph:** distingue estados remotos, mas exige login, internet,
  registro de aplicativo e gestão de token;
- **verificar as pastas inteiras:** simples, mas pendências antigas, sem
  relação com o lote, bloqueariam o resultado do lote atual;
- **leitura local dos arquivos do lote:** sem login nem dependência nova,
  limitada ao que o cliente local expõe.

## Decisão

Ao final do lote, acompanhar somente os arquivos que o lote criou ou alterou
em `ATU` e `HIS`, identificados por comparação de nome, tamanho e data antes e
depois da execução. O estado é lido localmente pela Cloud Files API, com o
modo de exposição de placeholders ligado apenas na thread da consulta e
restaurado em seguida. Os arquivos são abertos só com `FILE_READ_ATTRIBUTES` e
`FILE_FLAG_OPEN_REPARSE_POINT`, sem ler conteúdo nem forçar download.

Um arquivo é sincronizado quando é placeholder e está `IN_SYNC`. Qualquer outro
estado dentro de uma raiz de sincronismo é pendente. A opção
`verify_onedrive_sync` vem ligada por padrão, fica salva no `config.json` e é
desabilitada na interface quando `ATU` ou `HIS` estão fora do OneDrive.

## Consequências

- não há login, internet, serviço, elevação nem dependência nova;
- a espera acontece somente no momento do backup e pode ser interrompida sem
  afetar os backups já gravados;
- não é possível distinguir "na fila", "enviando" e "bloqueado por erro": por
  isso o aplicativo alerta após 1 minuto, permite continuar aguardando e
  oferece o botão para abrir `ATU` quando o sincronismo fica pendente;
- a regra depende do comportamento do cliente OneDrive no Windows; OneDrive
  corporativo e SharePoint usam o mesmo mecanismo, mas não foram testados;
- o campo novo no `config.json` é aditivo; configurações antigas assumem o
  valor padrão.

## Evidências e referências

- `src/core/onedrive_sync.py` e `src/gui/onedrive_sync_worker.py`;
- `tests/test_onedrive_sync.py`, `tests/test_onedrive_sync_worker.py`,
  `tests/test_backup_worker.py` e `tests/test_gui_presentation.py`;
- `docs/USO_EXECUTAVEL.md` e `docs/EXECUTABLE_USAGE.en.md`;
- teste real somente leitura em pasta do OneDrive e teste do beta
  `1.19.0-beta.1` pelo mantenedor.
