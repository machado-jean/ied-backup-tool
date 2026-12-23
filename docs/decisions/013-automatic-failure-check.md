# ADR 013 — Verificação automática de falhas reais

- Estado: Aceita
- Data: 2026-12-23
- Responsável: mantenedor do projeto
- Substitui: ADR 007, somente no consentimento e nos eventos consultados
- Substituída por: nenhuma

## Contexto

O programa perguntava se podia consultar os eventos do Windows sempre que a
sessão anterior não terminava normalmente. Desligar o computador ou encerrar
pelo Gerenciador de Tarefas também causava a pergunta, sem que houvesse erro.
Travamentos ficavam de fora, e o Windows que grava os eventos sem o nome dos
campos nunca era reconhecido.

## Decisão

Na abertura, uma thread separada verifica cada sessão interrompida do mesmo
executável. Só conta como falha:

- um erro não tratado que o próprio programa gravou no log daquela sessão; ou
- um evento `Application Error` 1000 ou `Application Hang` 1002 com o mesmo
  executável, caminho e PID, de 2 minutos antes a 30 minutos depois do último
  sinal da sessão.

Havendo falha, o programa grava os campos sanitizados no log local, avisa uma vez
e oferece abrir a pasta dos logs. Sem falha, grava só uma linha no log.

A consulta passa a ser feita sem perguntar, porque é local, restrita ao próprio
programa e não exige administrador. Continua proibido acessar dumps, solicitar
UAC ou enviar dados. Marcadores, retenção e concorrência seguem a ADR 007.

## Consequências

- o usuário só vê uma janela quando há algo a investigar;
- um evento sem PID é aceito por nome, caminho e horário;
- se a consulta falhar, o marcador é mantido e a próxima abertura tenta de novo;
- ampliar os dados lidos ou enviá-los exige nova avaliação de privacidade.

## Evidências

- `src/core/crash_diagnostics.py`;
- `src/gui/failure_checker.py`;
- `tests/test_crash_diagnostics.py`.
