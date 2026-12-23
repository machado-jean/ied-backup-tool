# Mapa do código

Onde fica cada parte do IED Backup Manager, com os testes e os documentos de
cada área. Serve para abrir o arquivo certo sem varrer o repositório; o motivo e
os fluxos estão em [`ARQUITETURA.md`](ARQUITETURA.md).

Seções: Planejamento e gravação · Tipos de IED · Configuração e projetos ·
Interface · Atualização · Diagnóstico e textos · Release e documentação ·
Arquivos acima de 400 linhas.

O nome entre parênteses é a área usada nas mensagens de commit.

## Planejamento e gravação (`backup`)

| Assunto | Arquivos em `src/core/` | Testes |
| --- | --- | --- |
| Plano do lote, individual e agrupado | `backup_planner.py`, `backup_service.py`, `backup_models.py` | `test_backup_service.py` |
| Execução e duplicidades | `backup_executor.py`, `backup_duplicates.py`, `progress.py` | `test_backup_service.py`, `test_backup_worker.py` |
| `ATU`, `HIS`, quarentena e nomes já gravados | `storage.py`, `path_validation.py` | `test_storage.py`, `test_path_validation.py` |
| Nome do ZIP e identificador do projeto | `naming.py` | `test_naming.py` |
| ZIP, metadados e SHA256 | `zipper.py`, `backup_metadata.py`, `hashing.py`, `integrity.py` | `test_zipper.py`, `test_backup_metadata.py`, `test_hashing.py`, `test_integrity.py` |
| Limpeza do `HIS` | `history_cleanup.py` | `test_history_cleanup.py` |
| Gravação segura e bloqueios do Windows | `file_ops.py` | `test_file_ops.py`, `test_project_store.py` |
| Sincronismo com o OneDrive | `onedrive_sync.py` | `test_onedrive_sync.py`, `test_onedrive_sync_worker.py` |

Linha de comando: `src/main.py`. Regra de agente: `.claude/rules/nucleo.md`.
Decisões: ADRs 001 a 004, 006, 007 e 010.

## Tipos de IED (`ied`)

| Família | Módulo em `src/core/project_types/` | Apoio | Testes |
| --- | --- | --- | --- |
| Contrato e registro | `base.py`, `registry.py` | — | `test_project_types.py` |
| Siemens DIGSI | `digsi.py` | `src/core/digsi.py`, `detector.py` | `test_digsi.py`, `test_detector.py` |
| SEL QuickSet e Architect | `sel.py` | — | `test_sel_project_type.py` |
| ABB PCM600 | `pcm600.py` | `src/core/pcm600.py` | `test_pcm600.py` |
| INGETEAM INGESYS | `ingeteam.py` | — | `test_ingeteam_project_type.py` |
| GE Multilin e EnerVista UR | `ge_multilin.py` | — | `test_ge_multilin_project_type.py` |

Regras de detecção, versão e conteúdo:
[`LOGICA_IDENTIFICACAO_IEDS.md`](LOGICA_IDENTIFICACAO_IEDS.md).

## Configuração e projetos (`projetos`)

| Assunto | Arquivos | Testes |
| --- | --- | --- |
| `config.json` local e `AppConfig` | `src/config/config_manager.py` | `test_config_manager.py` |
| Lista central e importação | `src/config/project_store.py`, `src/core/local_drives.py` | `test_project_store.py` |
| Status por cor | `src/core/project_status.py` | `test_project_status.py` |
| Executáveis antigos | `src/core/old_executables.py` | `test_projects_window.py` |

Decisões: ADR 005 e ADR 011.

## Interface (`interface`)

| Assunto | Arquivos em `src/gui/` | Testes |
| --- | --- | --- |
| Entrada, modos e encerramento | `app.py`, `runtime.py`, `resources.py`, `shutdown.py` | `test_projects_window.py`, `test_gui_presentation.py` |
| Comum às janelas principais | `app_window.py`, `language_button.py`, `message_box.py`, `elided_label.py` | `test_gui_presentation.py` |
| Lista de projetos | `projects_window.py`, `project_dialog.py`, `found_projects_dialog.py`, `status_dot.py` | `test_projects_window.py` |
| Janela do projeto | `main_window.py`, `preview_table.py`, `backup_application_service.py` | `test_gui_presentation.py`, `test_backup_application_service.py` |
| Confirmação, resumo e limpeza | `backup_confirmation.py`, `execution_summary_dialog.py`, `summary_text.py`, `history_cleanup_window.py` | `test_execution_summary_dialog.py` |
| Configurações e instruções | `settings_window.py`, `storage_paths.py`, `startup_instructions.py` | `test_path_validation.py`, `test_gui_presentation.py` |
| Workers | `preview_worker.py`, `backup_worker.py`, `onedrive_sync_worker.py`, `folder_search_worker.py`, `project_status_checker.py`, `update_worker.py` | `test_worker_lifecycle.py`, `test_backup_worker.py` |
| Estilo e temas | `theme.py`, `app_style.py`, `assets/` | `test_gui_presentation.py`, `test_projects_window.py` |

Regra de agente: `.claude/rules/interface.md`.

## Atualização (`atualizacao`)

- Consulta ao GitHub: `src/core/update_checker.py`, com `test_update_checker.py`.
- Download, SHA256, troca e volta: `src/core/self_updater.py` e
  `src/gui/self_update.py`, com `test_self_updater.py`.
- Decisões: ADR 008 e ADR 012.

## Diagnóstico e textos (`suporte`)

- Logs e marcador de cada sessão: `src/core/app_logging.py`, com
  `test_app_logging.py`. Falha real na sessão anterior:
  `src/core/crash_diagnostics.py`, chamado por `failure_checker.py`, com
  `test_crash_diagnostics.py` (ADR 013). Janelas de aviso:
  `src/gui/message_box.py`, com `test_message_box.py`. `src/core/logger.py` atende a linha de comando.
- Coletor externo: `scripts/Collect-Diagnostics.ps1` e
  `scripts/COLETAR_DIAGNOSTICO.cmd`.
- Textos em `pt_BR` e `en_US`: `src/core/i18n.py`, com `test_i18n.py`.

## Release e documentação (`release`, `docs`)

- Versão: `src/version.py`. Pacote: `scripts/release.ps1`. Publicador:
  `scripts/PUBLISH_RELEASE.Template.ps1`, que usa `scripts/Check-ReleaseCi.ps1`.
  Procedimento: [`RELEASE.md`](RELEASE.md).
- Capturas públicas: `scripts/capture_documentation_screenshots.py`, com dados
  de [`examples/`](examples/README.md).
- Catálogo de documentos: [`README.md`](README.md).
- Travas do Claude Code, limites das instruções e este mapa:
  `test_development_foundation.py`. Módulo novo fora do mapa reprova o teste.
- Testes: `test_help_document.py` e `test_license.py`; `tests/conftest.py` destrói
  as janelas que sobram entre os testes.

## Arquivos acima de 400 linhas

Medidos na v2.0.0. Ler por intervalo. Dividir só com refactor mecânico, um
arquivo por Pull Request, quando uma mudança já for passar por ele.

| Arquivo | Linhas | Divisão sugerida |
| --- | --- | --- |
| `src/gui/main_window.py` | 1707 | Montagem da tela, prévia e execução do lote |
| `src/gui/projects_window.py` | 952 | Tabela com status, e procura e importação |
| `src/core/i18n.py` | 878 | Um arquivo por idioma |
| `src/core/storage.py` | 766 | Leitura de nomes, movimentação e quarentena |
| `src/core/backup_planner.py` | 670 | Plano individual e plano agrupado |
| `src/core/app_logging.py` | 549 | Log e consulta a encerramentos do Windows |
| `src/config/project_store.py` | 488 | Cadastro e procura de `config.json` |
| `scripts/Collect-Diagnostics.ps1` | 651 | Manter: precisa ser um arquivo só |
| `tests/test_gui_presentation.py` | 717 | Por janela |
| `tests/test_backup_service.py` | 652 | Individual, agrupado e conflitos |
| `tests/test_projects_window.py` | 611 | Lista, cadastro e executáveis antigos |
| `tests/test_storage.py` | 445 | Junto com `storage.py` |

Documentos longos, para ler por seção: `USO_EXECUTAVEL.md` (744), `README.md` da
raiz (468) e `HELP.md` (449).
