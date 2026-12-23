# Quickstart: validar o seletor exato

**Feature**: `005-seletor-exato-modelos`. Roda em cópia isolada do pacote (Constituição IV) antes da instalação real. Detalhes de código ficam nas tarefas.

## Pré-requisitos

- Omnigent 0.26.0 instalado pelo `ia-wsl`; `claude` 2.1.x e `agy` 1.6.x logados.
- Cópia isolada do pacote `omnigent` (o procedimento dos testes anteriores, em `tests/atualizacao.sh`).

## Cenários

1. **Aplicar e reverter** (SC-006): `python3 -I patches/troca-agente/apply.py <cópia> --dry-run`, depois aplicar; `compile()`/`node --check` passam; `--revert` devolve todos os arquivos ao hash original; reaplicar é idempotente.
2. **Claude, versão exata** (US1, SC-001): abrir nova sessão Claude, listar modelos, ver "Sonnet 5.5", "Sonnet 5.6", "Opus 5.5", "Opus 5.6", "Haiku 5.5", "Fable 5.2". Escolher "Opus 5.6" e confirmar na sessão que o processo roda `--model claude-opus-5-6` e o seletor mostra "Opus 5.6".
3. **Arquivo local** (FR-002/SC-003): acrescentar uma linha em `~/.config/omnigent-personalizado/claude-models.json`, reabrir o seletor e ver o modelo novo sem tocar no repositório. JSON quebrado não derruba a lista.
4. **Esforço no Claude** (US3): escolher modelo e esforço; ver só os níveis do modelo (Opus 4.6 sem `xhigh`); sessão iniciada com `--effort`; trocar esforço no meio da conversa sem perder contexto.
5. **Antigravity** (US2): ver Neon, Carbon, Helium, Hydrogen, Orchestrator e os Claude do `agy`; escolher Carbon + High e confirmar `agy --model gemini-4-carbon-high`; Carbon não oferece XHigh (conforme `agy models`).
6. **Troca em sessão** (US5): trocar de versão/esforço no campo de mensagem; recusa com aviso quando ocupado; sincroniza após `/model` feito no terminal.
7. **Falhas** (FR-008/FR-011): desligar o `claude`/`agy` do PATH, abrir nova sessão: mensagem em português e criação com o padrão ainda possível.
8. **Bifurcar e trocar de host** (FR-013): modelo e esforço preservados, com aviso se o destino não os tem.
9. **Regressão**: troca de agente, modos do Antigravity, ordenação e tradução pt-BR continuam funcionando.
