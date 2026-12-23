# Plano de Melhorias Técnicas

[Português](PLANO_MELHORIAS.md) | [English](ROADMAP.en.md)

Este documento registra o roadmap ativo, o histórico de marcos implementados e
decisões pausadas ou descartadas. Ele serve como referência pesquisável para
retomar decisões técnicas sem depender apenas do histórico de conversa.

## Roadmap Ativo

As versões abaixo são estimativas pragmáticas. A ordem pode mudar se surgir uma
correção urgente, um novo tipo de IED com arquivo real de teste ou uma melhoria
operacional claramente necessária.

| Versão estimada | Marco | Entregas previstas |
| --- | --- | --- |
| `v1.20.0` | Novos tipos de IED | Adicionar novos fabricantes/softwares somente quando houver amostras limpas/sanitizadas e regra confiável de identificação, versão e arquivos incluídos. |

## Histórico Implementado

Esta seção registra os principais marcos já entregues. Ela não substitui release
notes detalhadas, mas ajuda a entender a evolução técnica do projeto.

| Versão | Marco | Entregas principais |
| --- | --- | --- |
| `v2.0.2` | Lista e avisos | Ordenação pelas colunas, projetos inativos fora da verificação, aviso de pasta sincronizada uma vez por projeto ou com arquivo acima de 100 MB, aviso de falha somente quando ela ocorreu e reinício por atualização sem alarme falso. |
| `v2.0.1` | Gravação mais segura | Recusa do ZIP quando o arquivo muda depois da prévia, nova tentativa em bloqueios curtos do Windows, proteção do `ATU` em falha parcial e cópia de recuperação dos cadastros. |
| `v2.0.0` | Lista central de projetos | Um só executável para vários projetos, com configuração central sem administrador, importação dos `config.json` existentes, status por cor com verificação periódica, atualização do executável pelo próprio programa e interface renovada. |
| `v1.19.0` | Verificação de sincronismo com OneDrive | Aguarda, ao final do lote, que os arquivos gravados em ATU e HIS sincronizem com o OneDrive, por leitura local e sem login; alerta após 1 minuto e oferece abrir ATU quando fica pendente; agrupa acompanhantes SEL do mesmo projeto com comentários diferentes; mostra o aviso de pasta sincronizada somente ao gerar backups. |
| `v1.18.2` | Timestamp de arquivos relacionados e polimento visual | Usa a maior data de modificação entre todos os arquivos incluídos no backup, corrige o seletor de retenção da Limpeza HIS e simplifica os badges de downloads. |
| `v1.18.0` | Identidade por família e decisão entre softwares | Trata mudança somente de versão como atualização do mesmo backup atual; solicita decisão explícita quando a mesma SE aparece em outra família; usa a composição do `IED-PACK` para arquivar somente os individuais cobertos. |
| `v1.0.0` | Versão inicial funcional | Primeira versão consolidada do fluxo de backup, com processamento de arquivos de projeto, geração de ZIP padronizado e organização entre backup atual e histórico. |
| `v1.1.0` | Preparação para multiplos tipos de IED | Estrutura preparada para receber adaptadores por fabricante/software, reduzindo acoplamento das regras específicas no fluxo principal. |
| `v1.4.2` | Segurança operacional de pastas | Validação de `ATU`/`HIS`, bloqueio de pastas iguais, criação assistida de pastas ausentes, revalidação antes de gerar backup e aviso para pastas sincronizadas. |
| `v1.5.0` | Metadados em todos os ZIPs | Criação de `IEDS-BACKUP-INFO.txt` em todos os backups, com nome do backup, projeto, software, etapa, arquivos incluídos, tamanho e datas. |
| `v1.5.2` | SHA256 dos arquivos de origem | Registro de SHA256 dos arquivos incluídos no ZIP, sem colocar hash no nome do backup. |
| `v1.5.3` | Aviso para pastas sincronizadas | Alerta para `ATU`/`HIS` em pastas como OneDrive, SharePoint, Dropbox, Google Drive ou iCloud. |
| `v1.5.4` | ABB PCM600 `.apcmp` | Suporte ampliado de ABB PCM600 de `.pcmp` para `.pcmp` e `.apcmp`. |
| `v1.5.5` | Splash screen | Tela de carregamento e ajuste na ordem de inicialização para melhorar a percepção de abertura do executável. |
| `v1.6.0` | Integridade avançada | Leitura de SHA256 em ZIPs existentes, detecção de mesma identidade técnica com conteúdo divergente, status `Conflito SHA` e bloqueio da execução enquanto houver conflito. |
| `v1.7.0` | Movimentação mais transacional | Validação do ZIP antes de tocar em `ATU`/`HIS`, cópia temporária dentro da pasta de destino, publicação controlada e progresso real por bytes em compactação/cópia. |
| `v1.8.0` | Worker thread e cancelamento | Execução em `QThread`, GUI responsiva durante backups grandes e cancelamento controlado antes de publicar o próximo backup. |
| `v1.9.0` | Ajuda pública/profissional | Criação de `docs/HELP.md`, botão `Ajuda` / `Help`, documentação de uso, limitações conhecidas, troubleshooting, privacidade e exemplos de metadados. |
| `v1.9.1` | Ajuda online no GitHub | Botão `Ajuda` apontando para o `HELP.md` público no repositório. |
| `v1.10.0` | Verificação de atualizações | Consulta ao último release público no GitHub, aviso clicável quando há nova versão e tratamento silencioso de falhas de rede. |
| `v1.10.1` | Nome fixo do executável | Executável distribuído como `IED_Backup_Manager.exe`, mantendo a versão na interface, splash, release folder e tag Git. |
| `v1.10.2` | Licença e autoria | Licença non-commercial, notas públicas de licença, indicador `©` na GUI e link para o repositório. |
| `v1.10.3` | Download direto do executável | Aviso de atualização abrindo o link fixo `/releases/latest/download/IED_Backup_Manager.exe`. |
| `v1.10.4` | Texto do aviso de atualização | Ajuste do texto para indicar que clicar no aviso baixa a nova versão. |
| `v1.10.5` | Revisão pública do repositório | Varredura de dados sensíveis, exemplos genéricos, confirmação do `.gitignore` e ajuste de contraste do indicador `©`. |
| `v1.11.0` | Refatoração estrutural | Extração de componentes GUI, application service, renderização da prévia, resumo/confirmação textual, `BackupStatus`, planner, executor, duplicados e metadados em módulos menores. |
| `v1.12.0` | Quarentena operacional | Pasta `IED-QUARENTENA` para arquivos parciais ou suspeitos em falhas raras, nota `.txt` com origem/motivo/erro e limpeza automática quando um backup válido cobre o caso. |
| `v1.13.0` | Limpeza controlada de HIS | Janela `Limpeza HIS`, retenção configurável, preservação do backup mais recente por `SOFTWARE + PROJETO + ETAPA`, prévia com tamanho e exclusão apenas por seleção/confirmação manual. |
| `v1.14.0` | Documentação visual e contribuição pública | Screenshots públicos, exemplos artificiais em `docs/examples`, README profissional, `CONTRIBUTING.md`, templates de issue/pull request e roadmap reorganizado para novos IEDs. |
| `v1.15.0` | GE Multilin / EnerVista UR | Novo adaptador para ambientes GE por pasta de SE, incluindo `.ENV` opcional e subpastas de IED com `.urs`/`.urk`; ZIP preserva subpastas e metadados registram resumo dos IEDs e versões GE. |
| `v1.15.1` | Documentação da lógica de identificação | Novo documento `docs/LOGICA_IDENTIFICACAO_IEDS.md` explicando regras de identificação, arquivos incluídos, versão automática/manual, casos especiais de INGETEAM e GE Multilin, e comportamento do `IED-PACK`. |
| `v1.16.0` | Documentação bilíngue e Help por idioma | Arquivos públicos separados em português/inglês, alternância entre idiomas no GitHub e botão `Ajuda` / `Help` abrindo a documentação conforme o idioma ativo da interface. |
| `v1.16.1` | Correção da versão GE no nome do ZIP | O prefixo GE passa a usar a maior versão de IED/aplicação `GEMULTILIN` dos headers `.urs/.urk`; `GE UR Setup` dos `.cid/.icd` permanece apenas como metadado de desenvolvimento. |
| `v1.16.2` | Compatibilidade GE Vernova / UR Setup | O prefixo GE passa a aceitar headers `GEVERNOVA` em `.urs/.urk` e a comparar também versões `GE Digital Energy UR Setup` / `Multilin UR Setup` em `.cid/.icd`, usando a maior versão encontrada. |
| `v1.16.3` | Diagnóstico e prévia em segundo plano | Correção da data de modificação dentro do ZIP, log diário em `%LOCALAPPDATA%`, captura de exceções não tratadas e prévia do lote em worker para reduzir travamentos em pastas grandes. |
| `v1.17.0` | Padrão de nomes e polimento de uso real | Novo formato de nome do ZIP com data/hora legível e `NOME SOBRENOME`, campos separados de nome/sobrenome, detecção e renomeação assistida de backups antigos, revisão de traduções e ordem de inicialização corrigida para mostrar instruções antes da sugestão de renomeio. |
| `v1.17.1` | Estabilidade, diagnóstico e publicação | Corrige o ciclo de vida das threads Qt, registra encerramento normal, detecta sessões interrompidas, oferece coleta consentida e filtrada de eventos do Windows, adiciona `O que há de novo?` ao aviso de atualização e integra hash, CI e publicação validada de releases no GitHub. |
| `v1.17.2` | Temas e confirmação de publicação | Adiciona temas claro/escuro com preferência persistida, uniformiza geometria, contraste e contornos da interface e reforça o publicador com relatório de verificações, CI obrigatório da tag e confirmação humana imediatamente antes do GitHub Release. |
| `v1.17.3` | Diagnóstico concorrente e normalização da SE | Substitui o marcador compartilhado por arquivos individuais com UUID, PID, horário de criação do processo e caminho do executável; evita falsos alertas entre instâncias simultâneas, adiciona retenção automática dos marcadores e converte espaços no identificador do projeto em hífens (`SE CCC` → `SE-CCC`). |

## Itens Pausados ou Descartados

Estes itens foram avaliados, mas não fazem parte do roadmap ativo no momento.

| Item | Decisão | Motivo |
| --- | --- | --- |
| Relatórios operacionais | Pausado/descartado por enquanto | Pode gerar ruído no fluxo principal e não é uma necessidade operacional atual. |
| Integridade externa `.sha256` | Pausado/descartado por enquanto | O SHA256 interno dos arquivos de origem já atende melhor ao escopo atual; arquivos externos adicionariam manutenção e possível confusão. |
| Assinatura de código | Pausada | Pode reduzir alertas de SmartScreen, mas envolve custo, gestão de certificado e decisão de distribuição. |
| Empacotamento automático em cada alteração | Fora do fluxo normal | O executável deve ser gerado apenas quando a versão estiver validada e o usuário solicitar release. |

## Critérios Para Novos Tipos de IED

Para adicionar um novo fabricante/software, o projeto precisa de pelo menos uma
das seguintes entradas:

- arquivo público, artificial, limpo ou sanitizado;
- backup gerado a partir de um projeto vazio no software do fabricante;
- descrição confiável de onde extrair versão e quais arquivos devem compor o ZIP;
- regra clara de extensão principal e arquivos acompanhantes.

Arquivos compartilhados publicamente não devem conter:

- nomes reais de clientes, projetos, subestações ou colaboradores;
- IPs, usuários, credenciais ou caminhos internos;
- dados elétricos, ajustes, lógicas, topologias ou comunicação reais;
- qualquer informação confidencial ou sem permissão de publicação.

## Critérios Para Melhorias Operacionais

Melhorias futuras devem preferencialmente:

- resolver problema observado em teste real;
- reduzir risco operacional;
- melhorar clareza para o usuário;
- preservar a política de nomes e versionamento;
- incluir testes quando alterarem comportamento;
- atualizar documentação quando mudarem a experiência visível.

## Referencias Relacionadas

- [README.md](../README.md)
- [HELP.md](HELP.md)
- [USO_EXECUTAVEL.md](USO_EXECUTAVEL.md)
- [CONTRIBUTING.md](../CONTRIBUTING.md)
