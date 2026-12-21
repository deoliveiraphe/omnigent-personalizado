# Technical Research: Seletor de Modelos do Antigravity

**Feature**: `001-seletor-modelos-antigravity`  
**Date**: 2026-12-21  
**Target**: Omnigent `0.26.0` + Antigravity CLI (`agy`) `1.6.1`

## 1. Descoberta do catálogo no `agy` 1.6.1

- **Decisão**: Consultar dinamicamente `[agy_binary_path(), "models"]` com cache em memória (TTL de 60 s, apenas em resposta não vazia).
- **Evidência empírica**: Em stdout não-TTY, `agy models` emite linhas limpas separadas por tabulação `<id>\t<displayName>` (ex.: `gemini-4-neon-high\tGemini Neon (High)`, `gemini-pro-orchestrator-neon\tOrchestrator (Neon)`, `claude-opus-5-5-high\tClaude Opus 5.5 (High)`). O spinner (`Fetching available models...`) vai exclusivamente para `stderr`.
- **Alternativas rejeitadas**:
  - Lista estática hardcoded: os modelos variam por conta Google e atualizações do `agy`.
  - Chamar RPC `GetAvailableModels`: exige um processo `agy` já rodando; não funciona antes de abrir a sessão (`NewChatDialog` / `ForkSessionDialog`).

## 2. Seleção na inicialização da sessão

- **Descoberta**: `runner/native/orchestration.py` já lê `snapshot.get("model_override")` e passa `model=model` para `build_agy_launch()`, que já anexa `["--model", model]` ao `argv` do `agy`.
- **Verificação empírica**: `agy --model gemini-4-carbon-high` inicia diretamente no modelo `Gemini Carbon (High)` (confirmado no banner e rodapé do TUI).

## 3. Troca de modelo em sessão ativa (`/model <id>`)

- **Decisão**: Injetar `/model <id>` + `Enter` na pane tmux do `agy` (mesmo padrão usado por `cursor-native`, `kiro-native` e `devin-native`), precedido de verificação do composer pronto (`agy_permission_mode(pane) is not None`) e limpeza do campo (`C-u`).
- **Evidência empírica**:
  - `/model gemini-helium-medium` + `Enter` imprime `⎿  Model set to Gemini Helium (Medium)` e atualiza o rodapé para `auto · Gemini Helium · medium`.
  - `/model claude-opus-5-5-high` + `Enter` imprime `⎿  Model set to Claude Opus 5.5 (High)` e atualiza o rodapé para `auto · Claude Opus 5.5 · high`.
  - `/model gemini-pro-orchestrator-neon` + `Enter` imprime `⎿  Model set to Orchestrator (Neon)`.
  - Um ID inválido imprime `⎿  Invalid model "<id>" (...)`, permitindo falha rápida e limpa.
  - Em `gemini-pro-orchestrator` (Carbon), o rodapé exibe `Orchestrator · Gemini Neon · high`, enquanto o banner e a confirmação exibem `Orchestrator (Carbon)`. Portanto, a confirmação da troca compara o incremento de `Model set to ` na pane (e `Invalid model ` para erro), em vez de depender exclusivamente do texto do rodapé.
- **Proteção contra aprovação pendente / pane ocupada**: Se `agy_permission_mode(pane)` retornar `None` (cartão `needs you`, inicialização ou menu modal aberto), recusar com `RuntimeError` em português; o servidor (`routes_core.py`) já faz rollback automático de `model_override` quando `wake_for_model_change` e `_surface_model_change_forward_failure` detectam erro 503 do runner.

## 4. Fluxo ponta a ponta no Omnigent 0.26.0

### Backend (Python)
1. `harnesses/antigravity_native/bridge.py`:
   - `parse_agy_cli_model_options`, `list_agy_cli_model_options` (com cache TTL 60 s)
   - `agy_model_id_for_display_name` (mapeia `Display Name` → `id` do CLI)
   - `agy_pane_model` (lê modelo ativo da pane/rodapé/banner → `id` do CLI)
   - `inject_agy_model_command` (injeta `/model <id>` e confirma)
2. `host/connect.py`:
   - Adicionar ramo `if harness == "antigravity-native":` em `_handle_host_model_options`, seguindo o padrão exato de `devin-native`.
3. `runner/model_option_routes.py`:
   - Adicionar rota `GET /v1/sessions/{session_id}/antigravity-model-options` e incluir `if harness == "antigravity-native":` em `GET /v1/sessions/{session_id}/model-options`.
4. `server/routes/_sessions/common.py`:
   - Registrar `"antigravity-native-ui": "antigravity-model-options"` em `_MODEL_OPTIONS_ENDPOINT_BY_WRAPPER`.
5. `runner/app.py`:
   - Incluir `"antigravity-native"` no bloco `body_type == "model_change"` e despachar para `inject_agy_model_command` usando o mesmo lookup de `bridge_id` já usado em `permission_mode_change`.
6. `harnesses/antigravity_native/reader.py`:
   - Em `_maybe_emit_model_change`, traduzir `display_name` para o `id` do CLI quando encontrado no catálogo (evitando gravar nome legível incompatível com `--model`).
   - Em `_report_permission_mode`, observar também `agy_pane_model` (com debounce de 2 leituras iguais) e emitir `external_model_change` com o `id` do CLI, sincronizando tanto o modelo inicial quanto trocas via `/model` no terminal.

### Frontend (Web UI — JS)
1. `server/static/web-ui/assets/sessionsApi-D_w6Tw5q.js`:
   - Adicionar `"modelPicker"` às `capabilities` de `antigravity-native-ui`: `capabilities:[`skipPermissions`,`modelPicker`]`.
2. `server/static/web-ui/assets/NewChatDialog-CejmfvUl.js`:
   - Buscar modelos via `da(G, 'antigravity-native', Dc('antigravity-native'), {poll: Q === 'antigravity-native'})`.
   - Integrar a lista (`omniAgy`) em `Ml` (preservando o seletor de `Permission mode` quando `xl` também está ativo!), `Fl`, `Il`, `Ll`, resumo de modelo salvo (`iconKind === 'antigravity'`), `Uu` e `useEffect` de restauração.
3. `server/static/web-ui/assets/WorkflowRunRow-DXw3PVS5.js`:
   - Em `Eg`: `case 'antigravity-native-ui': return 'antigravity';`
   - Em `xg`: incluir `e === 'antigravity'` junto a `claude`/`codex` para preferir o modelo reportado (`r || n`) e resolver pelo catálogo (`Ot`).
4. `server/static/web-ui/assets/index-B49m9PLB.js`:
   - Em `_j`: `if (e === 'antigravity') return 'Antigravity';`
   - Em `bj`: incluir `antigravity: 'antigravity-native'`.
   - Em `Dj`: incluir `t === 'antigravity'` em `f` (`usesServerModelOptions`) e em `h` (`t === 'claude' || t === 'codex' || t === 'antigravity'`, ou ramo de `effectiveModel`) para exibir `u ?? c` (`llmModel` reportado pelo `agy`, com fallback para `sessionModelOverride`).
   - Em `Oe` (`@224202`): incluir `De === 'antigravity' ? 'antigravity-native' :`.
