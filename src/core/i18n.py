"""Small translation table for GUI, CLI, and status labels."""

from __future__ import annotations

DEFAULT_LANGUAGE = "pt_BR"

STATUS_TEXT = {
    "pt_BR": {
        "stored": "Novo",
        "replaced_current": "Atualiza ATU",
        "archived_history": "Arquivar HIS",
        "atu_duplicate": "Corrigir ATU",
        "sha_conflict": "Conflito SHA",
        "skipped_older": "Ignorado",
        "already_current": "Já atual",
        "software_choice": "Decisão necessária",
    },
    "en_US": {
        "stored": "New",
        "replaced_current": "Update ATU",
        "archived_history": "Archive HIS",
        "atu_duplicate": "Fix ATU",
        "sha_conflict": "SHA conflict",
        "skipped_older": "Skipped",
        "already_current": "Already current",
        "software_choice": "Decision required",
    },
}

MESSAGE_TEXT = {
    "pt_BR": {
        "planned": "PREVISTO",
        "problematic": "PROBLEMÁTICO",
        "executed": "EXECUTADO",
    },
    "en_US": {
        "planned": "PLANNED",
        "problematic": "PROBLEMATIC",
        "executed": "EXECUTED",
    },
}

UI_TEXT = {
    "pt_BR": {
        "filter_all": "Todos",
        "filter_ok": "Em dia",
        "filter_pending": "Pendentes",
        "filter_atu_newer": "ATU mais atual",
        "filter_error": "Com problema",
        "projects_no_match": "Nenhum projeto neste filtro.",
        "project_select_hint": "Selecione um projeto",
        "project_status": "Status",
        "status_checking": "Verificando...",
        "status_checked_at": "Verificado às {time}",
        "projects_refresh_tooltip": "Verificar o status de todos os projetos agora (F5)",
        "status_ok": "Tudo certo: o ATU tem o backup mais recente.",
        "status_project_folder_missing": "Pasta do projeto não encontrada: {detail}",
        "status_storage_not_configured": "As pastas ATU e HIS ainda não foram configuradas.",
        "status_atu_missing": "Pasta ATU não encontrada: {detail}",
        "status_his_missing": "Pasta HIS não encontrada: {detail}",
        "status_storage_invalid": "Pastas ATU e HIS inválidas: {detail}",
        "status_no_types": "Nenhum tipo de IED marcado. Abra o projeto e marque os tipos.",
        "status_version_required": "Falta informar a versão do software: {detail}",
        "status_unreadable": "Não foi possível verificar: {detail}",
        "status_no_files": "Nenhum arquivo dos tipos marcados foi encontrado na pasta do projeto.",
        "status_never_backed_up": "Sem backup no ATU: {detail} ({file_time})",
        "status_outdated": (
            "Backup pendente: {detail} é de {file_time}, e o do ATU, de {backup_time}."
        ),
        "status_atu_newer": (
            "O backup no ATU ({backup_time}) é mais atual que {detail} ({file_time})."
        ),
        "status_atu_newer_advice": (
            "Recomendado: atualizar a pasta deste PC com o backup do ATU antes de continuar."
        ),
        "projects_found": (
            "Projetos encontrados com config.json: {count}. Desmarque cópias antigas ou "
            "pastas que não quer na lista. Os arquivos originais serão mantidos."
        ),
        "projects_none_found": "Nenhum projeto novo com config.json foi encontrado.",
        "projects_search_running": (
            "Procurando projetos...\nPastas verificadas: {visited}\nEncontrados: {found}"
        ),
        "projects_search_computer": "No computador inteiro",
        "projects_search_folder": "Em uma pasta...",
        "projects_register": "Cadastrar selecionados",
        "old_executables_title": "Executáveis antigos",
        "old_executables_action": "Executáveis antigos...",
        "old_executables_found": (
            "Executáveis do IED Backup Manager nas pastas dos projetos: {count}. Eles usam o "
            "config.json antigo, que não acompanha as mudanças feitas na lista. Marque os que "
            "quer mover para a Lixeira. Em pasta compartilhada, confirme antes se outra pessoa "
            "ainda usa o arquivo."
        ),
        "old_executables_recycle": "Mover para a Lixeira",
        "old_executables_none": "Nenhum executável antigo foi encontrado nas pastas dos projetos.",
        "old_executables_failed": (
            "Não foi possível mover para a Lixeira. O arquivo pode estar aberto ou em uma pasta "
            "sem Lixeira, como a de rede. Estes arquivos não foram apagados:\n{paths}"
        ),
        "select_all": "Marcar todos",
        "select_none": "Desmarcar todos",
        "project_shortcut": "Pasta",
        "project_shortcuts": "Atalhos",
        "project_window_open": (
            "Projeto aberto em outra janela: {name}. Feche-a para voltar à lista."
        ),
        "project_name": "Nome do projeto",
        "project_folder": "Pasta do projeto",
        "project_new": "Novo projeto",
        "project_edit": "Editar projeto",
        "project_duplicate": "Duplicar",
        "project_open": "Abrir",
        "project_edit_action": "Editar",
        "project_remove": "Remover da lista",
        "project_find_existing": "Localizar existentes",
        "projects_title": "Projetos",
        "projects_filter": "Filtrar por nome ou pasta",
        "projects_back": "Projetos",
        "projects_back_tooltip": "Ir para a lista de projetos",
        "projects_empty": "Nenhum projeto cadastrado. Use Novo projeto ou Localizar existentes.",
        "projects_invalid": (
            "Arquivos de projeto que não puderam ser lidos (mantidos em disco): {files}"
        ),
        "project_last_backup": "Último backup",
        "project_copy_name": "{name} - cópia",
        "project_busy": "Aguarde o fim do backup para mudar de projeto.",
        "project_confirm_context": "Projeto: {name}\nPasta: {folder}\nATU: {atu}\nHIS: {his}",
        "project_folder_missing": (
            "A pasta do projeto não foi encontrada:\n{path}\n\nSelecione o novo local da pasta."
        ),
        "project_folder_invalid": "Selecione uma pasta de projeto existente.",
        "project_folder_duplicate": "Esta pasta já está cadastrada no projeto \"{name}\".",
        "project_config_loaded": (
            "Configuração lida do config.json desta pasta. O arquivo original será mantido."
        ),
        "project_remove_confirm": (
            "Remover \"{name}\" da lista?\n\nOs arquivos do projeto e as pastas ATU e HIS não "
            "serão apagados. As configurações deste projeto na lista serão perdidas."
        ),
        "project_save_failed": "Não foi possível salvar o projeto:\n{error}",
        "projects_operation_failed": "Não foi possível concluir a operação:\n{error}",
        "projects_register_local": (
            "Cadastrar o projeto desta pasta na lista?\n{path}\n\nO config.json original será "
            "mantido."
        ),
        "projects_already_open": (
            "O IED Backup Manager já está aberto com a lista de projetos. Use a janela que já "
            "está aberta."
        ),
        "identity_title": "Seus dados",
        "identity_message": "Nome e sobrenome entram no nome dos backups de todos os projetos.",
        "identity_button": "Seus dados",
        "action": "Ação",
        "already_current": "Já atuais",
        "archive_count": "Históricos",
        "atu_corrections": "Correções ATU",
        "sha_conflicts": "Conflitos SHA",
        "atu_folder": "Pasta ATU",
        "backup_failed": "Falha ao gerar backup",
        "backup_canceled_message": (
            "A execução foi cancelada antes de iniciar o próximo arquivo. "
            "Itens concluídos: {completed}."
        ),
        "backup_canceled_title": "Backup cancelado",
        "backup_processed_title": "Backups processados",
        "cancel": "Cancelar",
        "collaborator": "Colaborador",
        "completed_at": "Concluído em",
        "confirm_execution": "Confirmar execução",
        "continue_question": "Continuar?",
        "close": "Fechar",
        "current_folder": "Pasta atual",
        "crash_diagnostics_consent_message": (
            "A execução anterior terminou inesperadamente por volta de {time}.\n\n"
            "Local da execução:\n{path}\n\n"
            "Você permite consultar os eventos do Windows em uma janela de ±2 minutos "
            "e anexar ao log local somente os registros relacionados ao "
            "IED Backup Manager?\n\n"
            "Nenhum dado será enviado automaticamente e não é necessário acesso de administrador."
        ),
        "crash_diagnostics_consent_title": "Diagnóstico de encerramento inesperado",
        "crash_diagnostics_failed": (
            "Não foi possível consultar os eventos do Windows. O motivo foi registrado "
            "no log da aplicação."
        ),
        "crash_diagnostics_found": (
            "Foram anexados {count} evento(s) do Windows ao log local da aplicação."
        ),
        "crash_diagnostics_none": (
            "Nenhum evento do Windows relacionado ao aplicativo foi encontrado nesse horário."
        ),
        "crash_diagnostics_result_title": "Diagnóstico concluído",
        "destination": "Destino",
        "duplicate_files_found": "Foram encontrados arquivos antigos duplicados em ATU:",
        "duplicates_question": "Deseja mover esses arquivos problemáticos para HIS?",
        "duplicates_title": "Duplicidades em ATU",
        "dz5_type": "DIGSI 5 (.dz5)",
        "error_prefix": "ERRO",
        "execution": "Execução",
        "files_to_process": "Serão processados {count} backups.",
        "file": "Arquivo",
        "fill_fields": "Preencha",
        "fatal_startup_error": (
            "O aplicativo encontrou um erro ao iniciar.\n\n"
            "Erro: {error}\n\n"
            "Log: {log_file}"
        ),
        "first_name": "Nome",
        "generate_backups": "Gerar backups",
        "help": "Ajuda",
        "help_open_failed": "Não foi possível abrir a ajuda online: {url}",
        "history_cleanup": "Limpeza HIS",
        "history_cleanup_age": "Idade",
        "history_cleanup_confirm_message": (
            "Serão removidos {count} arquivo(s) de HIS, liberando aproximadamente {size}.\n\n"
            "Esta ação não pode ser desfeita. Continuar?"
        ),
        "history_cleanup_confirm_title": "Confirmar limpeza HIS",
        "history_cleanup_delete_action": "Remover",
        "history_cleanup_delete_selected": "Limpar selecionados",
        "history_cleanup_done_message": "{count} arquivo(s) removido(s) de HIS.",
        "history_cleanup_done_title": "Limpeza concluída",
        "history_cleanup_failed_title": "Falha na limpeza HIS",
        "history_cleanup_notice": (
            "HIS tem {count} arquivo(s) candidato(s) à limpeza ({size})."
        ),
        "history_cleanup_manual_after_backup": (
            "Limpeza HIS: existem {count} arquivo(s) candidato(s) à limpeza "
            "({size}). Revise os itens antes de remover."
        ),
        "history_cleanup_reason": "Motivo",
        "history_cleanup_refresh": "Atualizar prévia",
        "history_cleanup_retention_days": "Retenção em dias (0 desabilita)",
        "history_cleanup_select_all": "Selecionar todos",
        "history_cleanup_select_required": "Selecione ao menos um arquivo para limpar.",
        "history_cleanup_size": "Tamanho",
        "history_cleanup_summary": (
            "HIS: {total} arquivo(s), {total_size}. "
            "Candidatos: {candidates} arquivo(s), {candidate_size}."
        ),
        "ignored": "Ignorados",
        "integrity_conflicts_found": (
            "Foram encontrados backups com a mesma identidade técnica, mas SHA256 "
            "diferente. A execução foi bloqueada para evitar sobrescrever ou arquivar "
            "um backup potencialmente divergente.\n\n{details}"
        ),
        "integrity_conflicts_title": "Conflitos de integridade",
        "his_folder": "Pasta HIS",
        "language_tooltip": "Idioma",
        "select_stage_placeholder": "Selecione uma etapa",
        "theme_dark_tooltip": "Usar tema escuro",
        "theme_light_tooltip": "Usar tema claro",
        "last_name": "Sobrenome",
        "license": "Licença",
        "license_message": (
            "IED Backup Manager<br>"
            "Copyright © 2026 Jean Carlos Machado.<br><br>"
            "Disponibilizado para uso gratuito e não comercial, conforme a licença "
            "do projeto.<br><br>"
            'Repositório: <a href="{url}">{url}</a>'
        ),
        "license_tooltip": "Licença e autoria",
        "legacy_backup_rename_done": "{count} backup(s) antigo(s) renomeado(s).",
        "legacy_backup_rename_failed_title": "Falha ao renomear backups antigos",
        "legacy_backup_rename_message": (
            "Foram encontrados {count} backup(s) com o padrão antigo de nome.\n\n"
            "Eles não serão usados no versionamento atual até serem renomeados.\n\n"
            "{details}\n\n"
            "Deseja renomear agora?"
        ),
        "legacy_backup_rename_title": "Backups antigos encontrados",
        "mode": "Modo",
        "new": "Novos",
        "onedrive": "OneDrive",
        "onedrive_verify_sync": "Verificar sincronismo com OneDrive",
        "onedrive_verify_sync_tooltip": (
            "Ao final do lote, aguarda até os arquivos criados ou movidos em ATU e "
            "HIS ficarem sincronizados com o OneDrive."
        ),
        "onedrive_unavailable_tooltip": (
            "Indisponível: as pastas ATU e HIS precisam estar dentro do OneDrive. "
            "Fora do OneDrive: {folders}"
        ),
        "onedrive_waiting_title": "Sincronismo com OneDrive",
        "onedrive_waiting_progress": (
            "Aguardando o OneDrive sincronizar os arquivos do lote em ATU e HIS...\n\n"
            "Sincronizados: {synced} de {total}"
        ),
        "onedrive_stop_waiting": "Parar de aguardar",
        "onedrive_slow_title": "OneDrive ainda sincronizando",
        "onedrive_slow_message": (
            "{count} arquivo(s) do lote ainda não sincronizaram após 1 minuto:\n\n"
            "{files}\n\n"
            "Confira o ícone do OneDrive na barra de tarefas. Continuar aguardando?"
        ),
        "onedrive_synced_message": (
            "OneDrive: {count} arquivo(s) do lote sincronizados em ATU e HIS."
        ),
        "onedrive_pending_message": (
            "Atenção: {count} arquivo(s) do lote ainda não estão sincronizados com o "
            "OneDrive. Os backups foram gravados, mas confira o OneDrive antes de "
            "considerar o lote concluído:\n{files}"
        ),
        "onedrive_error_message": (
            "Não foi possível verificar o sincronismo com o OneDrive ({error}). "
            "Os backups foram gravados; confira o OneDrive manualmente."
        ),
        "onedrive_pending_title": "Backups processados, sincronismo pendente",
        "no_digsi_found": "Nenhum arquivo DIGSI 5 encontrado nesta pasta.",
        "no_new_backups": "Não há backups novos para processar.",
        "no_project_files_found": "Nenhum arquivo de projeto suportado encontrado nesta pasta.",
        "nothing_to_execute": "Nada a executar",
        "open_atu": "Abrir ATU",
        "open_his": "Abrir HIS",
        "no": "Não",
        "preview": "Prévia do lote",
        "preview_loading": "Processando arquivos...",
        "preview_loading_detail": (
            "Varredura em andamento. Aguarde enquanto os arquivos da pasta são analisados."
        ),
        "preview_note": "PRÉVIA: nenhum arquivo foi criado ou movido ainda.",
        "progress_finished": "Backups concluídos.",
        "progress_cancel_pending": (
            "Cancelamento solicitado. O arquivo atual será finalizado antes de parar."
        ),
        "progress_cancel_requested": (
            "Cancelamento solicitado.\nFinalizando a operação atual antes de parar..."
        ),
        "progress_fixing_atu": "Corrigindo duplicidades em ATU...",
        "progress_fixing_atu_detail": "Corrigindo duplicidades em ATU...\n{phase}: {percent}%",
        "progress_phase_archive_current": "Arquivando backup anterior",
        "progress_phase_copy_current": "Copiando backup final",
        "progress_phase_preparing": "Preparando",
        "progress_phase_zip": "Compactando arquivos",
        "progress_processing_file": (
            "Processando arquivo {index}/{total}\n{file}\n{phase}: {percent}%"
        ),
        "progress_starting": "Preparando processamento...",
        "progress_title": "Gerando backups",
        "process_from_current": "Processar apenas a partir do backup atual",
        "project": "Projeto",
        "refresh": "Atualizar",
        "replaced_current": "Substituições em ATU",
        "required_config": "Configure nome, sobrenome, ATU e HIS antes de gerar backup.",
        "required_fields": "Campos obrigatórios",
        "required_stage": "Selecione a etapa antes de gerar backup.",
        "required_type": "Selecione ao menos um tipo de arquivo suportado.",
        "required_software_version": (
            "Não foi possível detectar a versão de {file}. Informe a versão do software."
        ),
        "required_manual_software_version": "Informe a versão do software para {type}.",
        "save": "Salvar",
        "select": "Selecionar",
        "settings": "Configurações",
        "settings_invalid": "Configuração inválida",
        "settings_pending": "Configuração pendente",
        "settings_required": "Salve as configurações antes de gerar backup.",
        "select_folder_title": "Selecionar pasta",
        "splash_loading": "Carregando...",
        "splash_loading_modules": "Carregando módulos...",
        "splash_opening_application": "Abrindo aplicação...",
        "splash_preparing_interface": "Preparando interface",
        "splash_reading_settings": "Lendo configurações...",
        "storage_folder_missing_message": (
            "{label} não existe:\n\n{path}\n\nDeseja criá-la agora?"
        ),
        "storage_folder_missing_title": "Pasta não encontrada",
        "storage_folder_not_directory": "{label} aponta para um arquivo, não uma pasta: {path}",
        "storage_folder_open_failed": "Não foi possível abrir a pasta: {path}",
        "storage_paths_create_failed": "Não foi possível criar ou validar as pastas: {error}",
        "storage_paths_invalid_title": "Pastas ATU/HIS inválidas",
        "storage_paths_missing_message": (
            "As seguintes pastas não existem:\n\n{paths}\n\nDeseja criá-las agora?"
        ),
        "storage_paths_missing_title": "Criar pastas ATU/HIS",
        "storage_paths_nested_message": (
            "{detail}\n\nEssa configuração pode confundir o versionamento. Deseja continuar?"
        ),
        "storage_paths_nested_title": "Atenção aos caminhos ATU/HIS",
        "storage_paths_synced_message": (
            "As seguintes pastas parecem estar em diretórios sincronizados:\n\n"
            "{details}\n\n"
            "Se houver arquivos grandes, bloqueados ou sincronização pendente, "
            "o backup pode demorar, falhar ou o aplicativo pode parecer travado."
        ),
        "storage_paths_synced_title": "Pasta sincronizada detectada",
        "stage": "Etapa",
        "stage_description": "Descrição",
        "stage_description_option": "Descrição livre",
        "stage_description_placeholder": "Opcional; deixe vazio quando não se enquadrar",
        "summary": "Resumo",
        "summary_archived_line": "Históricos arquivados: {count}",
        "summary_archived_title": "Históricos arquivados",
        "summary_atu_line": "Correções em ATU: {count}",
        "summary_atu_title": "Correções em ATU",
        "summary_current_line": "Já estavam atuais: {count}",
        "summary_current_title": "Já estavam atuais",
        "summary_sha_conflict_line": "Conflitos SHA: {count}",
        "summary_sha_conflict_title": "Conflitos SHA",
        "summary_replaced_line": "ATU atualizado: {count}",
        "summary_replaced_title": "ATU atualizado",
        "summary_skipped_line": "Ignorados por serem antigos: {count}",
        "summary_skipped_title": "Ignorados por serem antigos",
        "summary_stored_line": "Novos backups criados: {count}",
        "summary_stored_title": "Novos backups criados",
        "summary_total_line": "Total analisado: {total}",
        "summary_total_title": "Total analisado",
        "software_version": "Versão do software",
        "software_choice_title": "Backup de outro software encontrado",
        "software_choice_message": (
            "Já existe backup atual para {project}, criado com outro software.\n\n"
            "Backup(s) existente(s): {existing}\n"
            "Novo backup: {new}\n\n"
            "Manter os dois: considera partes diferentes do mesmo desenvolvimento; "
            "todos permanecem em ATU.\n\n"
            "Substituir existente: considera um novo desenvolvimento; os backups "
            "existentes vão para HIS e o novo permanece em ATU.\n\n"
            "Cancelar: não cria, move ou modifica arquivos."
        ),
        "software_choice_keep": "Manter os dois",
        "software_choice_replace": "Substituir existente",
        "software_replace_confirm": (
            "Confirma a substituição para {project}?\n\n"
            "Os backups atuais de {existing} serão movidos para HIS. "
            "O novo backup de {new} passará a ser o atual."
        ),
        "software_pack_conflict": (
            "Já existe um IED-PACK atual para {project}. Um backup individual não "
            "pode substituí-lo sem remover a cobertura dos demais softwares.\n\n"
            "Gere novamente o backup agrupado com os tipos desejados."
        ),
        "ingeteam_software_version": "v",
        "software_version_placeholder": "Ex.: 5.5.4",
        "timestamp": "Data/Hora",
        "total": "Total",
        "type": "Tipos",
        "update_available": "Nova versão disponível! Clique para baixar.",
        "update_available_tooltip": "Clique para baixar a versão {version}.",
        "update_whats_new": "O que há de novo?",
        "update_install": "Versão {version} disponível. Atualizar agora",
        "update_install_tooltip": "Baixa a nova versão, troca o executável e reabre o programa.",
        "update_title": "Atualização",
        "update_downloading": "Baixando a versão {version}...\n{received} de {total} MB",
        "update_restarting": "Abrindo a nova versão. Isso pode levar alguns segundos...",
        "update_busy": "Aguarde o fim do backup para atualizar.",
        "update_failed": (
            "Não foi possível atualizar. A versão atual foi mantida, e a página de download "
            "será aberta no navegador.\n\nDetalhe: {error}"
        ),
        "version": "Versão",
        "yes": "Sim",
    },
    "en_US": {
        "filter_all": "All",
        "filter_ok": "Up to date",
        "filter_pending": "Pending",
        "filter_atu_newer": "ATU newer",
        "filter_error": "With problems",
        "projects_no_match": "No project matches this filter.",
        "project_select_hint": "Select a project",
        "project_status": "Status",
        "status_checking": "Checking...",
        "status_checked_at": "Checked at {time}",
        "projects_refresh_tooltip": "Check the status of every project now (F5)",
        "status_ok": "All good: ATU has the latest backup.",
        "status_project_folder_missing": "Project folder not found: {detail}",
        "status_storage_not_configured": "The ATU and HIS folders are not configured yet.",
        "status_atu_missing": "ATU folder not found: {detail}",
        "status_his_missing": "HIS folder not found: {detail}",
        "status_storage_invalid": "Invalid ATU and HIS folders: {detail}",
        "status_no_types": "No IED type selected. Open the project and select the types.",
        "status_version_required": "Software version not provided: {detail}",
        "status_unreadable": "Could not check: {detail}",
        "status_no_files": "No file of the selected types was found in the project folder.",
        "status_never_backed_up": "No backup in ATU: {detail} ({file_time})",
        "status_outdated": (
            "Backup pending: {detail} is from {file_time}, and the one in ATU from {backup_time}."
        ),
        "status_atu_newer": (
            "The backup in ATU ({backup_time}) is newer than {detail} ({file_time})."
        ),
        "status_atu_newer_advice": (
            "Recommended: update the folder on this PC from the ATU backup before continuing."
        ),
        "projects_found": (
            "Projects found with config.json: {count}. Clear old copies or folders you do "
            "not want in the list. The original files will be kept."
        ),
        "projects_none_found": "No new project with config.json was found.",
        "projects_search_running": (
            "Searching for projects...\nFolders checked: {visited}\nFound: {found}"
        ),
        "projects_search_computer": "On the whole computer",
        "projects_search_folder": "In a folder...",
        "projects_register": "Register selected",
        "old_executables_title": "Old executables",
        "old_executables_action": "Old executables...",
        "old_executables_found": (
            "IED Backup Manager executables in the project folders: {count}. They use the old "
            "config.json, which does not follow changes made in the list. Select the ones to "
            "move to the Recycle Bin. In a shared folder, first check whether someone else "
            "still uses the file."
        ),
        "old_executables_recycle": "Move to Recycle Bin",
        "old_executables_none": "No old executables were found in the project folders.",
        "old_executables_failed": (
            "Could not move to the Recycle Bin. The file may be open or in a folder without a "
            "Recycle Bin, such as a network one. These files were not deleted:\n{paths}"
        ),
        "select_all": "Select all",
        "select_none": "Clear all",
        "project_shortcut": "Folder",
        "project_shortcuts": "Shortcuts",
        "project_window_open": (
            "Project open in another window: {name}. Close it to return to the list."
        ),
        "project_name": "Project name",
        "project_folder": "Project folder",
        "project_new": "New project",
        "project_edit": "Edit project",
        "project_duplicate": "Duplicate",
        "project_open": "Open",
        "project_edit_action": "Edit",
        "project_remove": "Remove from list",
        "project_find_existing": "Find existing",
        "projects_title": "Projects",
        "projects_filter": "Filter by name or folder",
        "projects_back": "Projects",
        "projects_back_tooltip": "Go to the project list",
        "projects_empty": "No registered projects. Use New project or Find existing.",
        "projects_invalid": "Project files that could not be read (kept on disk): {files}",
        "project_last_backup": "Last backup",
        "project_copy_name": "{name} - copy",
        "project_busy": "Wait for the backup to finish before changing projects.",
        "project_confirm_context": "Project: {name}\nFolder: {folder}\nATU: {atu}\nHIS: {his}",
        "project_folder_missing": (
            "The project folder was not found:\n{path}\n\nSelect the new folder location."
        ),
        "project_folder_invalid": "Select an existing project folder.",
        "project_folder_duplicate": "This folder is already registered in the project \"{name}\".",
        "project_config_loaded": (
            "Settings read from the config.json in this folder. The original file will be kept."
        ),
        "project_remove_confirm": (
            "Remove \"{name}\" from the list?\n\nThe project files and the ATU and HIS folders "
            "will not be deleted. The settings of this project in the list will be lost."
        ),
        "project_save_failed": "Could not save the project:\n{error}",
        "projects_operation_failed": "The operation could not be completed:\n{error}",
        "projects_register_local": (
            "Register the project in this folder?\n{path}\n\nThe original config.json will be "
            "kept."
        ),
        "projects_already_open": (
            "IED Backup Manager is already open with the project list. Use the window that is "
            "already open."
        ),
        "identity_title": "Your details",
        "identity_message": "First and last name are used in the backup names of every project.",
        "identity_button": "Your details",
        "action": "Action",
        "already_current": "Already current",
        "archive_count": "History",
        "atu_corrections": "ATU fixes",
        "sha_conflicts": "SHA conflicts",
        "atu_folder": "ATU folder",
        "backup_failed": "Backup failed",
        "backup_canceled_message": (
            "Execution was canceled before starting the next file. "
            "Completed items: {completed}."
        ),
        "backup_canceled_title": "Backup canceled",
        "backup_processed_title": "Backups processed",
        "cancel": "Cancel",
        "collaborator": "Collaborator",
        "completed_at": "Completed at",
        "confirm_execution": "Confirm execution",
        "continue_question": "Continue?",
        "close": "Close",
        "current_folder": "Current folder",
        "crash_diagnostics_consent_message": (
            "The previous execution ended unexpectedly around {time}.\n\n"
            "Execution location:\n{path}\n\n"
            "Do you allow the application to query Windows events in a ±2-minute window "
            "and append only records related to IED Backup Manager to the local log?\n\n"
            "No data will be sent automatically, and administrator access is not required."
        ),
        "crash_diagnostics_consent_title": "Unexpected exit diagnostics",
        "crash_diagnostics_failed": (
            "Windows events could not be queried. The reason was recorded in the application log."
        ),
        "crash_diagnostics_found": (
            "{count} Windows event(s) were appended to the local application log."
        ),
        "crash_diagnostics_none": (
            "No Windows events related to the application were found at that time."
        ),
        "crash_diagnostics_result_title": "Diagnostics complete",
        "destination": "Destination",
        "duplicate_files_found": "Older duplicate files were found in ATU:",
        "duplicates_question": "Do you want to move these problematic files to HIS?",
        "duplicates_title": "ATU duplicates",
        "dz5_type": "DIGSI 5 (.dz5)",
        "error_prefix": "ERROR",
        "execution": "Execution",
        "files_to_process": "{count} backups will be processed.",
        "file": "File",
        "fill_fields": "Fill in",
        "fatal_startup_error": (
            "The application found an error during startup.\n\n"
            "Error: {error}\n\n"
            "Log: {log_file}"
        ),
        "first_name": "First name",
        "generate_backups": "Generate backups",
        "help": "Help",
        "help_open_failed": "Could not open the online help: {url}",
        "history_cleanup": "HIS cleanup",
        "history_cleanup_age": "Age",
        "history_cleanup_confirm_message": (
            "{count} HIS file(s) will be removed, freeing approximately {size}.\n\n"
            "This action cannot be undone. Continue?"
        ),
        "history_cleanup_confirm_title": "Confirm HIS cleanup",
        "history_cleanup_delete_action": "Delete",
        "history_cleanup_delete_selected": "Clean selected",
        "history_cleanup_done_message": "{count} HIS file(s) removed.",
        "history_cleanup_done_title": "Cleanup completed",
        "history_cleanup_failed_title": "HIS cleanup failed",
        "history_cleanup_notice": (
            "HIS has {count} cleanup candidate(s) ({size})."
        ),
        "history_cleanup_manual_after_backup": (
            "HIS cleanup: {count} file(s) are candidates for cleanup "
            "({size}). Review the items before removing them."
        ),
        "history_cleanup_reason": "Reason",
        "history_cleanup_refresh": "Refresh preview",
        "history_cleanup_retention_days": "Retention in days (0 disables)",
        "history_cleanup_select_all": "Select all",
        "history_cleanup_select_required": "Select at least one file to clean.",
        "history_cleanup_size": "Size",
        "history_cleanup_summary": (
            "HIS: {total} file(s), {total_size}. "
            "Candidates: {candidates} file(s), {candidate_size}."
        ),
        "ignored": "Ignored",
        "integrity_conflicts_found": (
            "Backups with the same technical identity but different SHA256 values "
            "were found. Execution was blocked to avoid overwriting or archiving a "
            "potentially divergent backup.\n\n{details}"
        ),
        "integrity_conflicts_title": "Integrity conflicts",
        "his_folder": "HIS folder",
        "language_tooltip": "Language",
        "select_stage_placeholder": "Select a stage",
        "theme_dark_tooltip": "Use dark theme",
        "theme_light_tooltip": "Use light theme",
        "last_name": "Last name",
        "license": "License",
        "license_message": (
            "IED Backup Manager<br>"
            "Copyright © 2026 Jean Carlos Machado.<br><br>"
            "Available for free non-commercial use under the project license."
            "<br><br>"
            'Repository: <a href="{url}">{url}</a>'
        ),
        "license_tooltip": "License and authorship",
        "legacy_backup_rename_done": "{count} old backup(s) renamed.",
        "legacy_backup_rename_failed_title": "Failed to rename old backups",
        "legacy_backup_rename_message": (
            "{count} backup(s) using the old filename pattern were found.\n\n"
            "They will not be used by the current versioning rules until renamed.\n\n"
            "{details}\n\n"
            "Rename now?"
        ),
        "legacy_backup_rename_title": "Old backups found",
        "mode": "Mode",
        "new": "New",
        "onedrive": "OneDrive",
        "onedrive_verify_sync": "Verify OneDrive sync",
        "onedrive_verify_sync_tooltip": (
            "At the end of the batch, waits until the files created or moved in ATU "
            "and HIS are synced with OneDrive."
        ),
        "onedrive_unavailable_tooltip": (
            "Unavailable: the ATU and HIS folders must be inside OneDrive. "
            "Outside OneDrive: {folders}"
        ),
        "onedrive_waiting_title": "OneDrive sync",
        "onedrive_waiting_progress": (
            "Waiting for OneDrive to sync the batch files in ATU and HIS...\n\n"
            "Synced: {synced} of {total}"
        ),
        "onedrive_stop_waiting": "Stop waiting",
        "onedrive_slow_title": "OneDrive still syncing",
        "onedrive_slow_message": (
            "{count} batch file(s) are not synced after 1 minute:\n\n"
            "{files}\n\n"
            "Check the OneDrive icon in the taskbar. Keep waiting?"
        ),
        "onedrive_synced_message": "OneDrive: {count} batch file(s) synced in ATU and HIS.",
        "onedrive_pending_message": (
            "Warning: {count} batch file(s) are not synced with OneDrive yet. The "
            "backups were written, but check OneDrive before considering the batch "
            "complete:\n{files}"
        ),
        "onedrive_error_message": (
            "Could not verify OneDrive sync ({error}). The backups were written; "
            "check OneDrive manually."
        ),
        "onedrive_pending_title": "Backups processed, sync pending",
        "no_digsi_found": "No DIGSI 5 file found in this folder.",
        "no_new_backups": "There are no new backups to process.",
        "no_project_files_found": "No supported project file found in this folder.",
        "nothing_to_execute": "Nothing to execute",
        "open_atu": "Open ATU",
        "open_his": "Open HIS",
        "no": "No",
        "preview": "Batch preview",
        "preview_loading": "Processing files...",
        "preview_loading_detail": (
            "Scan in progress. Wait while the folder files are analyzed."
        ),
        "preview_note": "PREVIEW: no file has been created or moved yet.",
        "progress_finished": "Backups completed.",
        "progress_cancel_pending": (
            "Cancellation requested. The current file will finish before stopping."
        ),
        "progress_cancel_requested": (
            "Cancellation requested.\nFinishing the current operation before stopping..."
        ),
        "progress_fixing_atu": "Fixing ATU duplicates...",
        "progress_fixing_atu_detail": "Fixing ATU duplicates...\n{phase}: {percent}%",
        "progress_phase_archive_current": "Archiving previous backup",
        "progress_phase_copy_current": "Copying final backup",
        "progress_phase_preparing": "Preparing",
        "progress_phase_zip": "Compressing files",
        "progress_processing_file": (
            "Processing file {index}/{total}\n{file}\n{phase}: {percent}%"
        ),
        "progress_starting": "Preparing processing...",
        "progress_title": "Generating backups",
        "process_from_current": "Process only from current backup",
        "project": "Project",
        "refresh": "Refresh",
        "replaced_current": "ATU updates",
        "required_config": "Configure first name, last name, ATU and HIS before generating backup.",
        "required_fields": "Required fields",
        "required_stage": "Select the stage before generating backup.",
        "required_type": "Select at least one supported file type.",
        "required_software_version": (
            "Could not detect the version of {file}. Enter the software version."
        ),
        "required_manual_software_version": "Enter the software version for {type}.",
        "save": "Save",
        "select": "Select",
        "settings": "Settings",
        "settings_invalid": "Invalid settings",
        "settings_pending": "Pending settings",
        "settings_required": "Save settings before generating backup.",
        "select_folder_title": "Select folder",
        "splash_loading": "Loading...",
        "splash_loading_modules": "Loading modules...",
        "splash_opening_application": "Opening application...",
        "splash_preparing_interface": "Preparing interface",
        "splash_reading_settings": "Reading settings...",
        "storage_folder_missing_message": (
            "{label} does not exist:\n\n{path}\n\nDo you want to create it now?"
        ),
        "storage_folder_missing_title": "Folder not found",
        "storage_folder_not_directory": "{label} points to a file, not a folder: {path}",
        "storage_folder_open_failed": "Could not open the folder: {path}",
        "storage_paths_create_failed": "Could not create or validate the folders: {error}",
        "storage_paths_invalid_title": "Invalid ATU/HIS folders",
        "storage_paths_missing_message": (
            "The following folders do not exist:\n\n{paths}\n\nDo you want to create them now?"
        ),
        "storage_paths_missing_title": "Create ATU/HIS folders",
        "storage_paths_nested_message": (
            "{detail}\n\nThis configuration may confuse versioning. Do you want to continue?"
        ),
        "storage_paths_nested_title": "Check ATU/HIS paths",
        "storage_paths_synced_message": (
            "The following folders appear to be inside synced directories:\n\n"
            "{details}\n\n"
            "If files are large, locked, or waiting for sync, the backup may take longer, "
            "fail, or the application may appear frozen."
        ),
        "storage_paths_synced_title": "Synced folder detected",
        "stage": "Stage",
        "stage_description": "Description",
        "stage_description_option": "Free description",
        "stage_description_placeholder": "Optional; leave empty when it does not apply",
        "summary": "Summary",
        "summary_archived_line": "History archived: {count}",
        "summary_archived_title": "History archived",
        "summary_atu_line": "ATU fixes: {count}",
        "summary_atu_title": "ATU fixes",
        "summary_current_line": "Already current: {count}",
        "summary_current_title": "Already current",
        "summary_sha_conflict_line": "SHA conflicts: {count}",
        "summary_sha_conflict_title": "SHA conflicts",
        "summary_replaced_line": "ATU updated: {count}",
        "summary_replaced_title": "ATU updated",
        "summary_skipped_line": "Skipped because older: {count}",
        "summary_skipped_title": "Skipped because older",
        "summary_stored_line": "New backups created: {count}",
        "summary_stored_title": "New backups created",
        "summary_total_line": "Total analyzed: {total}",
        "summary_total_title": "Total analyzed",
        "software_version": "Software version",
        "software_choice_title": "Backup from another software found",
        "software_choice_message": (
            "A current backup already exists for {project}, created with another software.\n\n"
            "Existing backup(s): {existing}\n"
            "New backup: {new}\n\n"
            "Keep both: treats them as different parts of the same development; "
            "all remain in ATU.\n\n"
            "Replace existing: treats this as a new development; existing backups "
            "move to HIS and the new one remains in ATU.\n\n"
            "Cancel: does not create, move, or modify files."
        ),
        "software_choice_keep": "Keep both",
        "software_choice_replace": "Replace existing",
        "software_replace_confirm": (
            "Confirm replacement for {project}?\n\n"
            "Current backups from {existing} will be moved to HIS. "
            "The new backup from {new} will become current."
        ),
        "software_pack_conflict": (
            "A current IED-PACK already exists for {project}. An individual backup "
            "cannot replace it without removing coverage for its other software.\n\n"
            "Generate the grouped backup again with the intended types."
        ),
        "ingeteam_software_version": "v",
        "software_version_placeholder": "Example: 5.5.4",
        "timestamp": "Date/Time",
        "total": "Total",
        "type": "Types",
        "update_available": "New version available! Click to download.",
        "update_available_tooltip": "Click to download version {version}.",
        "update_whats_new": "What's new?",
        "update_install": "Version {version} available. Update now",
        "update_install_tooltip": (
            "Downloads the new version, replaces the executable, and reopens the app."
        ),
        "update_title": "Update",
        "update_downloading": "Downloading version {version}...\n{received} of {total} MB",
        "update_restarting": "Opening the new version. This may take a few seconds...",
        "update_busy": "Wait for the backup to finish before updating.",
        "update_failed": (
            "Could not update. The current version was kept, and the download page will open "
            "in the browser.\n\nDetails: {error}"
        ),
        "version": "Version",
        "yes": "Yes",
    },
}


def status_label(status: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Return a translated label for an internal status code."""

    return STATUS_TEXT.get(language, STATUS_TEXT[DEFAULT_LANGUAGE]).get(status, status)


def message_label(key: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Return a translated log/message prefix."""

    return MESSAGE_TEXT.get(language, MESSAGE_TEXT[DEFAULT_LANGUAGE]).get(key, key)


def ui_text(key: str, language: str = DEFAULT_LANGUAGE) -> str:
    """Return translated UI text, falling back to the key when unknown."""

    return UI_TEXT.get(language, UI_TEXT[DEFAULT_LANGUAGE]).get(key, key)
