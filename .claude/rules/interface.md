---
paths:
  - "src/gui/**/*.py"
  - "assets/**"
---

# Interface PySide6

- Widget não contém regra de backup: monta o pedido, mostra a prévia e delega a
  `src/core/` ou a `backup_application_service.py`.
- Leitura de pasta, rede ou lote roda em worker. Fechar a janela espera ou
  aposenta o worker; nunca destruir um `QThread` em execução.
- Janelas são destruídas por `shutdown.destroy_windows` antes do fim do
  interpretador. Janela nova sem pai precisa passar por esse caminho.
- Estilo novo entra em `app_style.py` ou `theme.py`, pela propriedade `role`; os
  estilos locais que já existem saem quando a tela for alterada. Cor nova existe
  nos dois temas e entra no teste de contraste.
- Todo texto visível vem de `ui_text`, em `pt_BR` e `en_US`.
- Caminho longo usa `ElidedLabel`, com o texto completo no tooltip.
- `setText` em botão apaga o atalho de teclado: definir o atalho depois.
- Durante um backup, não trocar de projeto, fechar a janela nem atualizar o
  programa.
- Ação que apaga ou move arquivo pede escolha do usuário, sem nada marcado.

## Testes de interface

- `QT_QPA_PLATFORM=offscreen` e `--data-dir` ou `tmp_path`; nunca o cadastro
  real.
- Esperar o estado com `_wait`, não com tempo fixo.
- Simular bloqueio do Windows com `monkeypatch`, não com executável inválido:
  ele abre uma janela de erro no computador de quem testa.
- Mudança visual: conferir claro e escuro e refazer as capturas públicas.
