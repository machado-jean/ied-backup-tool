# ADR 011 — Lista central de projetos com um só executável

- Estado: Aceita
- Data: 2026-12-22
- Responsável: mantenedor do projeto
- Substitui: nenhuma (complementa a ADR 005)
- Substituída por: nenhuma

## Contexto

Até a v1.19.0, o executável e o `config.json` ficavam na pasta de cada projeto.
Com vários projetos, cada versão nova exigia trocar vários executáveis e cada
projeto novo exigia repetir nome, idioma e demais preferências. O núcleo já
recebia a pasta do projeto como parâmetro; a limitação estava na interface e na
configuração. O mantenedor definiu a v2.0.0 como a versão com um só executável,
de preferência sem permissão de administrador.

## Opções consideradas

- **Atalhos com `--project-dir`:** não exigem mudança, mas a configuração
  continua espalhada.
- **Lista central, um projeto aberto por vez:** resolve os dois problemas e
  reaproveita a tela atual.
- **Vários projetos abertos em abas:** exige separar a janela principal e
  controlar execuções simultâneas, sem necessidade comprovada.

## Decisão

- Abrir uma lista de projetos e trabalhar em um projeto por vez, em janela
  própria com a tela atual. Fechar essa janela devolve o uso da lista.
- Guardar os dados em `%LOCALAPPDATA%\IED Backup Manager\`: `settings.json` com
  o que é da pessoa (nome, idioma, tema) e `projects\<id>.json` com o que é de
  cada projeto. Nenhuma gravação exige elevação.
- Gravar esses arquivos por substituição atômica. Um projeto ilegível é
  informado e mantido no disco, sem impedir o uso dos demais.
- Uma pasta pertence a um só projeto cadastrado.
- Permitir uma única lista aberta por pasta de dados, com `QLockFile`.
- Bloquear a troca de projeto e o fechamento da janela durante o backup e a
  espera do OneDrive.
- Mostrar na lista só status, projeto, último backup e atalhos para pasta, `ATU` e
  `HIS`; o caminho aparece apenas para o projeto selecionado.
- Mostrar projeto, pasta, `ATU` e `HIS` na confirmação do backup.
- Indicar o status com uma cor e o motivo ao passar o mouse: verde quando o `ATU`
  está em dia, amarela quando há arquivo mais novo ou sem backup, azul quando o `ATU` tem
  backup mais atual que a pasta local, vermelha quando
  falta pasta ou configuração. Usar só nomes e datas, sem abrir arquivos, para não
  baixar arquivos que estão só na nuvem.
- Verificar os status a cada 2 minutos com a lista aberta e por um botão, porque outra
  pessoa pode atualizar um `ATU` compartilhado.
- Ler a data do último backup dos ZIPs do projeto no `ATU`, sem guardá-la.
- Importar `config.json` existentes sem alterar os originais, com procura nos
  discos locais ou em uma pasta. A procura lê apenas o que o usuário já acessa,
  sem elevação, e a pessoa escolhe o que cadastrar.
- Não abrir, na procura, `config.json` que exista só na nuvem, salvo se houver um
  executável do aplicativo na mesma pasta, para não provocar downloads.
- Não exportar nem importar a lista: pessoas e caminhos mudam entre PCs.
- Manter o modo original quando houver `config.json` ao lado do executável ou
  quando `--project-dir` for usado.

## Consequências

- Uma atualização exige trocar um só executável.
- Sem `config.json` ao lado, a primeira abertura mostra a lista, e não mais a
  configuração da pasta do executável.
- Copiar a pasta de um projeto para outro PC não leva o cadastro. É preciso
  cadastrá-lo de novo nesse PC.
- Depois da importação, o `config.json` original e o cadastro são
  independentes: mudar um não altera o outro.
- Os cadastros contêm nomes e caminhos reais e continuam sujeitos à ADR 005:
  locais, fora do Git e sem envio automático.
- A trava não alcança janelas no modo original. Elas podem gravar no mesmo
  `ATU`/`HIS` ao mesmo tempo, como já acontecia com vários executáveis.
- O `config.json` do modo original continua sendo gravado diretamente.
- Executáveis antigos nas pastas cadastradas só vão para a Lixeira se o usuário
  os marcar. Onde não há Lixeira, o arquivo é mantido e o usuário é avisado.
- O status não substitui a prévia: não detecta conflito de SHA256 nem arquivo
  antigo ausente do `HIS`.
- Não resolve vários projetos simultâneos. A atualização do executável está na ADR 012.

## Evidências e referências

- `src/core/project_status.py`, `src/config/project_store.py`,
  `src/gui/projects_window.py`,
  `src/gui/project_dialog.py` e `src/gui/app.py`;
- `tests/test_project_status.py`, `tests/test_project_store.py` e `tests/test_projects_window.py`;
- [ADR 005](005-local-configuration-and-private-data.md).
