# Tasks: Seletor de Modelos do Antigravity

**Input**: Design documents from `/specs/001-seletor-modelos-antigravity/`  
**Prerequisites**: `plan.md`, `spec.md`, `research.md`

## Phase 1: Setup & Verificação Prévia

- [x] T001 Confirmar todos os trechos alvo exatos (contagem == 1) nos arquivos originais (`.orig-troca-agente` / instalados) do Omnigent 0.26.0 para `host/connect.py`, `runner/model_option_routes.py`, `server/routes/_sessions/common.py`, `bridge.py`, `reader.py`, `runner/app.py` e os 4 bundles JS.

## Phase 2: Foundational (Descoberta e controle de modelos no `agy`)

- [x] T002 Adicionar em `patches/troca-agente/apply.py` (bloco `harnesses/antigravity_native/bridge.py`) as funções `parse_agy_cli_model_options`, `list_agy_cli_model_options` (com cache TTL 60 s), `agy_model_id_for_display_name`, `agy_pane_model` e `inject_agy_model_command`.

## Phase 3: User Story 1 — Escolher modelo ao abrir ou bifurcar sessão (P1)

**Goal**: Listar modelos reais do `agy` no diálogo de nova sessão e de bifurcação e iniciar o `agy` com `--model <id>`.

- [x] T003 [P] [US1] Adicionar em `patches/troca-agente/apply.py` o suporte a `antigravity-native` em `host/connect.py` (`host.model_options`).
- [x] T004 [P] [US1] Adicionar em `patches/troca-agente/apply.py` a capacidade `modelPicker` para `antigravity-native-ui` em `server/static/web-ui/assets/sessionsApi-D_w6Tw5q.js`.
- [x] T005 [US1] Atualizar `server/static/web-ui/assets/NewChatDialog-CejmfvUl.js` em `patches/troca-agente/apply.py` para consultar `antigravity-native`, exibir o seletor de modelos junto ao modo de permissão, e restaurar/salvar a escolha.

## Phase 4: User Story 2 — Trocar modelo durante sessão ativa (P1)

**Goal**: Permitir listar e trocar o modelo pelo menu do composer em sessões abertas do Antigravity com confirmação real e erro limpo quando ocupado/aguardando aprovação.

- [x] T006 [P] [US2] Adicionar em `patches/troca-agente/apply.py` a rota `/v1/sessions/{session_id}/antigravity-model-options` e o despacho em `/v1/sessions/{session_id}/model-options` em `runner/model_option_routes.py`.
- [x] T007 [P] [US2] Registrar `"antigravity-native-ui": "antigravity-model-options"` em `_MODEL_OPTIONS_ENDPOINT_BY_WRAPPER` em `server/routes/_sessions/common.py`.
- [x] T008 [P] [US2] Adicionar despacho de `body_type == "model_change"` para `antigravity-native` em `runner/app.py` chamando `inject_agy_model_command`.
- [x] T009 [P] [US2] Atualizar `WorkflowRunRow-DXw3PVS5.js` e `index-B49m9PLB.js` em `patches/troca-agente/apply.py` para habilitar o seletor de modelos no composer para `antigravity-native-ui` preservando "Trocar de agente…".

## Phase 5: User Story 3 — Sincronização do modelo ativo com o TUI (P2)

**Goal**: Refletir automaticamente na interface o modelo inicial do `agy` e trocas feitas diretamente no terminal via `/model`.

- [x] T010 [US3] Atualizar `harnesses/antigravity_native/reader.py` em `patches/troca-agente/apply.py` para normalizar `display_name` → CLI `id` em `_maybe_emit_model_change` e observar mudanças de modelo na pane dentro do watcher periódico.

## Phase 6: Verificação em Cópia Isolada, Documentação e Entrega

- [x] T011 Aplicar `apply.py` em cópia isolada do Omnigent 0.26.0, validar sintaxe Python/JS e testar reversão limpa com `--revert` (comparação byte a byte).
- [x] T012 Executar teste de integração real com cópia isolada do servidor/host Omnigent + `agy` 1.6.1 real: (a) `host.model_options` e `/model-options`, (b) criação com `--model` explícito, (c) troca ao vivo via PATCH + confirmação na pane e manutenção do contexto, (d) rejeição segura durante aprovação pendente, (e) sincronização TUI → Web.
- [x] T013 Atualizar `README.md` com o seletor de modelos do Antigravity, limitações, evidência de testes e contagem de arquivos no patch (21).
- [x] T014 Aplicar no Omnigent local (`./instalar.sh`), verificar `--dry-run`, commitar na branch `feat/seletor-modelos-antigravity`, fazer push e abrir Pull Request para `dev`.
