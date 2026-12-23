# Estado atual e ponto de retomada

[Português](ESTADO_ATUAL.md) | [English](CURRENT_STATE.en.md)

Atualizado em: **23 de dezembro de 2026**.

## Produto vigente

- aplicação: IED Backup Manager;
- versão publicada: **2.0.1**;
- versão pronta para publicar, em `src/version.py`: **2.0.2**;
- branch principal: `master`;
- plataforma: Windows 10/11;
- runtime de desenvolvimento/CI: Python 3.13;
- GUI: PySide6;
- distribuição: executável único `IED_Backup_Manager.exe` por PyInstaller.

O README descreve v2.0.2 como a versão atual. O histórico dos marcos e
as funções implementadas estão em `PLANO_MELHORIAS.md` e nas releases do GitHub.

## Capacidades consolidadas

- prévia antes de alterações;
- processamento individual, em lote e agrupado como `IED-PACK`;
- adaptadores DIGSI, SEL, PCM600, INGESYS e GE Multilin/EnerVista UR;
- metadados e SHA256 no ZIP;
- integridade, duplicidades e quarentena operacional;
- atualização de `ATU` e histórico em `HIS`;
- limpeza controlada do histórico;
- workers para prévia e execução;
- cancelamento em limites seguros;
- interface PT-BR/English e temas claro/escuro;
- logs e aviso na abertura seguinte somente quando houve erro ou travamento real;
- consulta e download passivos de nova versão;
- verificação opcional de sincronismo com o OneDrive ao final do lote;
- CI Windows com Ruff e Pytest;
- build e publicação de release com hashes e confirmação manual.

## Estrutura atual

O núcleo está em `src/core/`, os adaptadores em
`src/core/project_types/`, a GUI em `src/gui/`, a configuração em
`src/config/` e a CLI em `src/main.py`. A arquitetura detalhada está em
`ARQUITETURA.md`.

## Última validação observada

A **v2.0.1** foi publicada em 23 de dezembro de 2026 pelo publicador controlado:
commit `08fe7f6`, tag `v2.0.1`, CI de `master` e da tag aprovados e arquivos do
GitHub com os mesmos hashes do build local. O mantenedor atualizou da 2.0.0 para a
2.0.1 com `Atualizar agora`, a primeira atualização real pelo GitHub, e ela
funcionou.

Em 23 de dezembro de 2026, na v2.0.1:

- `python -m ruff check .`: aprovado;
- `python -m pytest`: **309 testes aprovados** em Python 3.13;
- `git diff --check`: aprovado.

A versão **1.19.0** acrescenta a verificação de sincronismo com o OneDrive
([ADR 010](decisions/010-onedrive-sync-verification-local-read.md)): ao final
do lote, somente os arquivos que o lote gravou em `ATU` e `HIS` são
acompanhados por leitura local, sem login nem elevação. A opção
`verify_onedrive_sync` vem ligada e fica desabilitada quando as pastas estão
fora do OneDrive. A mesma versão agrupa `.scd`/`.selaprj` do mesmo projeto SEL
com comentários diferentes, mostra o aviso de pasta sincronizada somente ao
gerar backups e corrige um encerramento inesperado quando a janela de
progresso fechava durante uma atualização.

O beta `1.19.0-beta.1` foi testado pelo mantenedor com `ATU` e `HIS` dentro do
OneDrive: o lote sincronizou e a espera terminou sem pendências. Esse teste
revelou os dois últimos ajustes acima, cobertos por testes de regressão.

O release local **v1.19.0** foi gerado por `scripts/release.ps1` e passou pela
verificação de hashes e assets. O smoke test isolado abriu a janela principal,
encerrou workers e event loop com código zero e não deixou marcador de sessão
órfão.

A **v1.19.0** foi publicada em 16 de dezembro de 2026 pelo publicador
controlado: commit `69a5ee9`, tag `v1.19.0`, CI de `master` e da tag aprovados.
O GitHub Release contém `IED_Backup_Manager.exe` (SHA256 `97f16e6c…c218`),
`IED_Backup_Manager_Diagnostics_Tool.zip` (SHA256 `1e39b1df…fcfa`) e
`SHA256SUMS.txt`, com hashes iguais aos do build local. O mantenedor testou a
atualização a partir da v1.18.2: o aviso de nova versão e o download da v1.19.0
funcionaram.

## Versão 2.0.0

Implementa a lista central de projetos da
[ADR 011](decisions/011-central-project-list.md) e a atualização pelo próprio
programa da [ADR 012](decisions/012-self-update-with-consent.md). Em 22 de dezembro
de 2026, Ruff e Pytest (**272 testes**) foram aprovados. O mantenedor testou os betas
em um PC com 8 projetos e relatou que funcionaram bem. A verificação periódica dos
status e o botão **Atualizar** entraram depois desse teste e têm só testes
automatizados.

O release local foi gerado por `scripts/release.ps1`, com hashes e assets verificados.
O smoke test isolado abriu e fechou com código zero na lista e no modo original.

A **v2.0.0** foi publicada em 22 de dezembro de 2026 (horário de Brasília) pelo
publicador controlado: commit `99c5f3b`, tag `v2.0.0`, CI de `master` e da tag
aprovados. O GitHub Release contém `IED_Backup_Manager.exe` (SHA256
`89255724…c2d6`), `IED_Backup_Manager_Diagnostics_Tool.zip` (SHA256
`1e39b1df…fcfa`) e `SHA256SUMS.txt`, com hashes iguais aos do build local.

A troca do executável foi testada localmente, com um servidor simulado. A primeira
atualização real pelo GitHub, da 2.0.0 para a 2.0.1, funcionou. O comportamento com
antivírus corporativo ainda não foi observado.

## Versão 2.0.1

O mantenedor testou o beta `2.0.1-beta.1` e relatou que funcionou. A versão traz:

- o ZIP novo é recusado se o arquivo mudou depois da prévia;
- bloqueios curtos de antivírus, indexador ou OneDrive são repetidos por até cerca de
  1,5 segundo;
- sobras temporárias bloqueadas não transformam um backup gravado em falha;
- uma falha depois que o backup anterior chegou ao `HIS` não deixa o `ATU` vazio;
- `config.json` e cadastros são gravados por substituição, e cada cadastro tem uma cópia
  `.bak`, usada se o original estiver danificado.

## Versão 2.0.2

Em 23 de dezembro de 2026, Ruff e Pytest (**339 testes**) foram aprovados. O
mantenedor testou os betas até a `2.0.2-beta.5` e relatou que funcionaram muito bem.
A versão traz:

- reinício por atualização informado no rodapé, no lugar do falso aviso de
  encerramento inesperado, e `Atualizar agora` como botão;
- aviso de pasta sincronizada uma vez por projeto, com fechamento automático, e de
  novo somente com arquivo acima de 100 MB;
- verificação automática de falhas da sessão anterior, sem pergunta
  ([ADR 013](decisions/013-automatic-failure-check.md));
- ordenação da lista pelo título das colunas; por padrão, problemas primeiro;
- projetos inativos, que mantêm o cadastro, ficam fora da verificação e aparecem no
  fim da ordem por status.

## Próxima prioridade conhecida

O roadmap ativo aponta **v1.20.0 — novos tipos de IED**. Um novo tipo somente
deve ser iniciado quando existir amostra limpa/sanitizada ou descrição técnica
confiável que permita testar:

- arquivo principal e extensões;
- arquivos acompanhantes;
- extração automática ou entrada manual de versão;
- identidade técnica e interação com `IED-PACK`;
- conteúdo do ZIP e metadados;
- compatibilidade com `ATU`, `HIS`, integridade e duplicidades.

Não há fabricante adicional aprovado ou amostra pública registrada neste
documento. Portanto, a retomada não deve inventar um novo adaptador.

## Ponto de retomada recomendado

1. Confirmar `git status --short --branch` e ler alterações locais.
2. Ler `AGENTS.md`, este documento, `PLANO_MELHORIAS.md` e ADRs relevantes.
3. Executar Ruff e Pytest antes de nova implementação.
4. Para novo IED, obter primeiro os insumos seguros e documentar a regra.
5. Criar testes do adaptador antes de integrá-lo ao registry e à GUI.
6. Atualizar documentação pública e este estado quando a etapa terminar.

## Decisões ou riscos abertos

- assinatura de código permanece pausada por custo e gestão de certificado;
- relatórios operacionais e integridade externa `.sha256` permanecem fora do
  roadmap ativo;
- builds automáticos a cada alteração não fazem parte do fluxo normal;
- novos tipos de IED dependem de amostras seguras e verificáveis;
- dados reais e configurações locais continuam fora do Git e precisam de backup
  privado separado.

## Como atualizar este arquivo

Atualize a data e somente fatos observáveis. Registre o último gate executado
quando encerrar uma etapa material. Remova pendências resolvidas, mas mova
decisões históricas importantes para ADRs ou roadmap antes de removê-las. Não
transforme este arquivo em changelog ou diário de conversa.
