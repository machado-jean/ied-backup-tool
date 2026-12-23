# ADR 012 — Atualização do executável pelo próprio programa, com clique do usuário

- Estado: Aceita
- Data: 2026-12-22
- Responsável: mantenedor do projeto
- Substitui: nenhuma (altera só a consequência "atualização continua passiva" da ADR 008)
- Substituída por: nenhuma

## Contexto

Com a lista central (ADR 011), cada usuário tem um só executável. A troca ainda era
manual e passava pelo navegador, que pede confirmação para arquivos não assinados.

## Opções consideradas

- Manter só o aviso com link: simples, mas exige fechar, baixar e substituir.
- Instalador ou serviço de atualização: exigiria outro componente e, em geral,
  administrador.
- O programa baixa, confere e troca o próprio executável: sem componente extra, mas
  precisa desfazer a troca quando algo falha.

## Decisão

Adotar a terceira opção. Nada é baixado nem trocado sem clique em `Atualizar agora`.

1. Aceitar apenas o arquivo `IED_Backup_Manager.exe` dos releases deste repositório,
   com o SHA256 informado pela API do GitHub, via HTTPS validado (ADR 008).
2. Baixar para a mesma pasta e conferir o SHA256 antes de qualquer troca.
3. Renomear o executável atual para `.old` e dar o nome dele ao novo.
4. Abrir a versão nova e só fechar a atual depois que a nova confirmar a abertura.
5. Apagar o `.old` só depois disso. Em qualquer falha, desfazer a troca, avisar e
   abrir a página de download.

A atualização é recusada durante um backup.

## Consequências

- Não exige administrador, desde que o usuário possa gravar na pasta do executável.
- O SHA256 vem do mesmo serviço que o arquivo. Ele detecta download corrompido ou
  trocado no caminho, mas não protege contra uma conta do GitHub comprometida. Só a
  assinatura de código cobriria esse caso.
- Antivírus ou política da empresa ainda podem bloquear um executável não assinado.
- Versões até a 1.19.0 não têm a função; a passagem para a 2.0.0 é manual.
- O release precisa manter o nome `IED_Backup_Manager.exe`.

## Evidências e referências

- `src/core/self_updater.py`, `src/gui/self_update.py`, `src/core/update_checker.py`;
- `tests/test_self_updater.py` e `tests/test_update_checker.py`;
- teste com executáveis reais e servidor local: troca concluída, SHA256 incorreto e
  versão nova que não abre.
