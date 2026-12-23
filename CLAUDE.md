# CLAUDE.md — IED Backup Manager

Instruções do Claude Code para este repositório. O contexto permanente do
produto, as invariantes operacionais e as fontes de verdade ficam em
[`AGENTS.md`](AGENTS.md): ler no início de toda tarefa que altere código. Este
arquivo define o ciclo de trabalho e aponta para o resto. O detalhe por área
fica em `.claude/rules/`, que carrega quando um arquivo da área é lido.

## Produto e stack

Aplicação Windows que cria backups rastreáveis de projetos de IED: atual em
`ATU`, anteriores em `HIS`. Um executável atende vários projetos.

Python 3.13 · PySide6 · pytest · Ruff · PyInstaller (um arquivo). Sem servidor,
conta ou permissão de administrador. Dependência nova só com aprovação do
usuário.

## Onde achar

- Código, testes e documentos por área: [`docs/code-map.md`](docs/code-map.md),
  antes de varrer pastas.
- Fronteiras entre `src/core/`, `src/config/` e `src/gui/`: `AGENTS.md`.
- Estado e próximo passo: [`docs/ESTADO_ATUAL.md`](docs/ESTADO_ATUAL.md).

## Economia de contexto

- Arquivos acima de 400 linhas: localizar com Grep e ler por intervalo. Os
  maiores estão em `docs/code-map.md`.
- Não ler inteiros `docs/USO_EXECUTAVEL.md`, `docs/HELP.md`, `README.md` e
  `docs/LOGICA_IDENTIFICACAO_IEDS.md`: usar `grep -n '^#'` e ler só a seção, ou
  delegar ao subagente `consultor-docs`.
- Delegar os testes ao `executor-testes` e a revisão do diff ao
  `revisor-codigo`; eles devolvem só o resumo.
- `/clear` entre tarefas diferentes e `/context` para ver o uso. Acima de 150
  mil tokens, terminar a etapa e recomeçar em conversa nova.

## Ciclo de trabalho (PDCA)

Toda tarefa começa com uma linha de classificação, como "Dificuldade 2: muda a
lista de projetos", que o usuário pode corrigir antes do Plan:

| Nível | Critério | Ciclo e modelos |
| --- | --- | --- |
| 1 · Simples | Um arquivo, texto, documentação ou correção pontual | Direto ao Do; Check só com `executor-testes` |
| 2 · Normal | Vários arquivos numa área, sem regra de backup | PDCA completo, modelos padrão |
| 3 · Complexo | `ATU`/`HIS`, ZIP, metadados, SHA256, atualização do executável, novo tipo de IED, formato de configuração, mais de uma área ou `[BLOQUEANTE]` repetido | PDCA completo; recomendar `/model` mais forte ou `opusplan` |

A sessão principal orquestra o ciclo; o classificador só recomenda o modelo.

1. **Plan:** investigar em modo somente leitura e apresentar arquivos, impactos
   e critérios de aceite. Aguardar a aprovação do usuário antes de editar.
2. **Do:** a sessão principal implementa só o aprovado. Mudança de escopo volta
   ao Plan.
3. **Check:** acionar em paralelo o `executor-testes` (gates e diff contra o
   plano) e o `revisor-codigo` (bugs, segurança, legibilidade). Falha de gate ou
   item `[BLOQUEANTE]` volta ao Do; `[SUGESTÃO]` fica a critério do usuário.
4. **Act:** registrar cada falha do Check numa linha de
   `.local/agent-failures.md` (data, agente, categoria, causa raiz). Achar a
   causa com os 5 Porquês. A cada dez registros, as duas categorias mais
   frequentes (Pareto) viram regra, teste ou hook, sem inflar este arquivo.

Hook à prova de erro: depois de cada Edit ou Write em `.py` de `src/`, `tests/`
ou `scripts/`, `.claude/hooks/lint-edited.mjs` roda o Ruff só nesse arquivo e
devolve os problemas na hora.

Dois erros do mesmo tipo no mesmo agente, em tarefas parecidas, indicam subir o
`model:` dele um nível. Contradição ou esquecimento na sessão costuma ser
contexto cheio: `/clear` antes de trocar de modelo. Medir com `/cost`.

## Comandos e Definition of Done

Rodar na raiz, no PowerShell:

| Mudança | Comando mínimo |
| --- | --- |
| Qualquer `.py` | `.\.venv\Scripts\python.exe -m ruff check .` e `.\.venv\Scripts\python.exe -m pytest` |
| Interface | os anteriores e conferência visual nos temas claro e escuro |
| Tela documentada | `scripts/capture_documentation_screenshots.py`, com dados fictícios |
| Executável | `scripts/release.ps1`, em segundo plano, e o smoke test de `docs/RELEASE.md` |
| Antes do Pull Request | todos os gates e `git diff --check` |

Aprovar testes pelo **código de saída**, não pelo texto "passed": não encadear
`| tail` ou `| head` no `pytest`, porque o pipe esconde o código. Na v2.0.0, uma
falha ao encerrar passou despercebida assim, com todos os testes aprovados.

Feito significa: gates verdes, teste focado para cada mudança de comportamento,
par PT-BR/English atualizado no mesmo Pull Request e nenhuma afirmação de que
algo funciona sem ter rodado a verificação.

## Git e GitHub

- Remoto público: `github.com/machado-jean/ied-backup-tool`.
- `master` recebe Pull Request: branch temática (`feat/`, `fix/`, `refactor/`,
  `docs/`, `chore/`, `test/`), CI verde e squash merge.
- Commits novos em `tipo(área): resumo`, com as áreas de `docs/code-map.md`
  (`fix(interface): ...`).
- Commit, push, merge, tag, release e mudanças no GitHub só com autorização
  explícita. Force-push é proibido.
- A tag e o GitHub Release são criados só pelo publicador, que o usuário roda no
  próprio terminal (`docs/RELEASE.md`). Não alterar o repositório enquanto ele
  estiver rodando.
- Refactor é mecânico: mover código sem mudar comportamento, um arquivo por Pull
  Request, com os mesmos totais de testes antes e depois.

## Proibições permanentes

- Versionar `config.json`, arquivos reais de IED, `releases/`, executáveis ou
  dados de cliente, subestação, rede ou colaborador. O repositório é público;
  exemplos usam `SE-AAA`, `ETD-BBB`, `VAO-ZZZ` e `NOME SOBRENOME`.
- Contornar as invariantes operacionais de `AGENTS.md`.
- Desligar a validação de certificado, SHA256 ou qualquer teste para passar.
- Testar com o cadastro real do usuário: usar `--data-dir` com pasta temporária.

## Esperas longas

Build, instalação de dependências e CI rodam em segundo plano
(`run_in_background`) e avisam ao terminar, sem polling nem `sleep`. Para o CI,
`gh run watch <id> --exit-status`. Testar o executável só depois que o build
terminar.

## Documentação

Regras de escrita em `.claude/rules/documentacao.md`; catálogo em
[`docs/README.md`](docs/README.md).
