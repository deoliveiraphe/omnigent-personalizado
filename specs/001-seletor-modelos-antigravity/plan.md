# Implementation Plan: Seletor de Modelos do Antigravity

**Branch**: `feat/seletor-modelos-antigravity` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

Habilitar seleção de modelos do Antigravity (`agy`) no Omnigent `0.26.0` tanto ao criar/bifurcar sessões quanto durante uma sessão ativa, com sincronização bidirecional com o terminal TUI. A solução reaproveita integralmente os contratos nativos do Omnigent (`host.model_options`, `/v1/sessions/{id}/model-options`, `model_override`, `model_change`, `external_model_change` e a capacidade `modelPicker` da interface), adicionando descoberta dinâmica via `agy models` e troca ao vivo via `/model <id>` na pane tmux, empacotados de forma atômica e reversível em `patches/troca-agente/apply.py`.

## Technical Context

**Language/Version**: Python 3.12 (backend Omnigent + `apply.py`) e JavaScript ES Modules minificados (bundles `web-ui` do Omnigent 0.26.0)  
**Primary Dependencies**: Stdlib Python + infraestrutura já instalada do Omnigent 0.26.0 (`FastAPI`, `httpx`, `tmux`, `agy` 1.6.1) e `node --check` para validação JS  
**Storage**: Persistência nativa do Omnigent (`Conversation.model_override` e `reported_model`) + cache em memória (TTL 60 s) da saída de `agy models`  
**Testing**: Testes unitários do parser/matcher, teste de aplicação/reversão em cópia isolada do pacote Omnigent 0.26.0, teste ponta a ponta com servidor + host + `agy` 1.6.1 reais (criação com modelo, troca ao vivo, rejeição com aprovação pendente e sincronização TUI → Web) e verificação da interface via Chrome/Playwright ou HTTP API  
**Target Platform**: WSL 2 (Ubuntu), systemd de usuário, navegador web do usuário  
**Project Type**: Patch atômico sobre pacote Python/JS instalado (`patches/troca-agente/apply.py`)  
**Performance Goals**: Listagem de modelos em cache < 50 ms (cold fetch ~1–2 s); troca ao vivo de modelo confirmada em < 5 s  
**Constraints**: Compatibilidade exata com Omnigent 0.26.0 + `ia-wsl-patch-ui`; zero segredos no repo; reversão 100% limpa com `--revert`  
**Scale/Scope**: 4 arquivos Python novos no `EDITS` (`host/connect.py`, `runner/model_option_routes.py`, `server/routes/_sessions/common.py`) + extensões em arquivos já presentes em `EDITS` (`bridge.py`, `reader.py`, `runner/app.py`, `sessionsApi`, `NewChatDialog`, `WorkflowRunRow`, `index`) — total de 21 arquivos no patch.

## Constitution Check

- [x] **I. Patch Atômico e Reversível**: Todas as edições em `patches/troca-agente/apply.py`, contagem exata == 1, `compile()` / `node --check` antes de gravar, backups `.orig-troca-agente`, teste de `--revert`.
- [x] **II. Segurança e Privacidade**: Nenhum token ou dado pessoal em código/specs; escrita via `.tmp` + `os.replace()`.
- [x] **III. Compatibilidade 0.26.0 + `ia-wsl`**: Validação `omnigent-0.26.0.dist-info`; trechos JS compatíveis com `ia-wsl-patch-ui`; "Trocar de agente…" e modos de permissão preservados.
- [x] **IV. Verificação em Cópia Isolada**: Teste completo em cópia isolada antes de aplicar no Omnigent real do usuário.
- [x] **V. SDD e Simplicidade**: Spec Kit completo (`constitution` → `spec` → `research` → `plan` → `tasks` → `analyze` → `implement`) reutilizando os contratos existentes do Omnigent sem rotas inventadas.

## Project Structure

### Documentation (this feature)

```text
specs/001-seletor-modelos-antigravity/
├── spec.md
├── research.md
├── plan.md
└── tasks.md
```

### Source Code (repository root)

```text
patches/troca-agente/apply.py   # Patch atômico estendido (21 arquivos alvo no Omnigent 0.26.0)
README.md                       # Documentação atualizada (mudanças, uso, testes, contagem de arquivos)
```

**Structure Decision**: O repositório contém apenas o patch atômico (`patches/troca-agente/apply.py`), scripts `bin/`, units `systemd/` e documentação; toda a alteração de código desta feature entra como entradas declarativas no dicionário `EDITS` de `patches/troca-agente/apply.py`, mantendo a mesma arquitetura das features anteriores.

## Complexity Tracking

Nenhuma violação à constituição identificada.
