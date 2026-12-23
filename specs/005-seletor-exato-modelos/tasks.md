---

description: "Tarefas: Seletor exato de harness, modelo, versão e esforço"
---

# Tasks: Seletor Exato de Harness, Modelo, Versão e Esforço

**Input**: `specs/005-seletor-exato-modelos/` (plan.md, spec.md, research.md, data-model.md, contracts/model-catalog.md, quickstart.md)

**Tests**: a Constituição IV exige verificação em cópia isolada, então há um script de teste (`tests/seletor-exato.sh`) e tarefas de verificação por história. Tudo roda só em cópias do pacote, nunca no Omnigent de produção.

**Organização**: por história de usuário. Todo código vai para `patches/troca-agente/apply.py` como substituições exatas (contagem == 1); os caminhos abaixo são do pacote `omnigent` alvo do patch.

## Formato: `[ID] [P?] [História] Descrição com caminho`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência)
- Como todas as edições entram no mesmo `apply.py`, "paralelo" vale para as âncoras nos arquivos-alvo e para a investigação; a escrita no `apply.py` é sequencial.

## Phase 1: Setup

- [x] T001 Criar `tests/seletor-exato.sh` (esqueleto): monta cópia isolada com tradução pt-BR, aplica o patch, roda `compile()`/`node --check`, `--revert` e compara hashes, no estilo de `tests/atualizacao.sh`. Deve falhar enquanto não houver edições.
- [x] T002 [P] Mapear no pacote 0.26.0 as âncoras únicas das edições: `harnesses/claude_native/main.py` (`_claude_alias_row`, `probe_claude_model_options`), `host/connect.py` (ramo `antigravity-native` de `_handle_host_model_options`), `runner/model_option_routes.py`, `server/static/web-ui/assets/NewChatDialog-*.js`, `index-*.js`, `claudeNativeModels-*.js`. Anotar em `research.md` (seção 4) as âncoras escolhidas.
- [x] T003 [P] Validar em cópia isolada como o Claude troca esforço no meio da conversa (evento `effort_change` vs `/effort` no terminal) e registrar a decisão em `research.md` (seção 2, ponto pendente).

## Phase 2: Foundational (bloqueia todas as histórias)

**Propósito**: campos novos do catálogo e derivação, base de todas as telas.

- [x] T004 Em `harnesses/claude_native/main.py`, estender `_claude_alias_row` para devolver `displayName` com versão derivada de `resolvedModel` (regra em data-model.md, "Regras de derivação"; cai no `displayName` do CLI se não extrair), `family` (`ModelRow.family`), `vendor` (`ModelRow.vendor`), `efforts` (`ModelRow.efforts`) (de `supportedEffortLevels`; ausente se `supportsEffort` falso) e `defaultEffort` (`ModelRow.defaultEffort`: `high` se existir, senão o do meio), preservando `id` e `model` (`ModelRow.id` imutável).
- [x] T005 Em `harnesses/claude_native/main.py`, ler `~/.config/omnigent-personalizado/claude-models.json` e mesclar ao catálogo: ignora `id` que já vem do CLI, `efforts` omitido herda da família, linhas marcadas `source: "local"` (`ModelRow.source`), JSON inválido ignorado com aviso no log sem quebrar (data-model.md, "Arquivo local").
- [ ] T006 [P] Em `host/connect.py` e `runner/model_option_routes.py`, no ramo `antigravity-native`, derivar `family` (`ModelRow.family`), `vendor` (`ModelRow.vendor`), `efforts` e `defaultEffort` dos sufixos `low|medium|high|xhigh` dos ids de `agy models`; ids sem sufixo (Orchestrator) ficam sem `efforts`; o `id` enviado continua `<prefixo>-<esforço>` (research.md, seção 3). **Mudou:** a derivação de família e esforço do Antigravity ficou na interface (sufixo do id), sem mexer em `host/connect.py` nem `runner/model_option_routes.py`; a identidade do modelo e a sincronização com o terminal continuam as da spec 001.
- [x] T007 [P] Em `bin/`, criar script que gera `~/.config/omnigent-personalizado/claude-models.json` inicial (Opus 5.6, Sonnet 5.6 e demais versões do picker confirmadas) somente se o arquivo não existir, e chamá-lo em `instalar.sh` sem reiniciar serviços.
- [x] T008 Registrar em `patches/troca-agente/apply.py` as edições T004 a T006 (contagem == 1, validação `compile()`, backup `.orig-troca-agente`) e fazer `tests/seletor-exato.sh` verificar aplicação, idempotência e `--revert`.

**Checkpoint**: o catálogo devolve os campos novos pelas rotas atuais; interface antiga continua funcionando.

## Phase 3: User Story 1 - Modelo e versão exatos do Claude (P1)

**Meta**: escolher "Sonnet 5.5", "Opus 5.6" etc. e iniciar exatamente nessa versão.

**Teste independente**: nova sessão Claude com uma versão que não é a mais nova; processo roda `--model` com o id exato e o seletor mostra o nome completo.

- [x] T009 [US1] Em `server/static/web-ui/assets/NewChatDialog-*.js`, listar os modelos do Claude pelo `displayName` com versão, agrupados por família, usando o catálogo já consultado por `da(G, 'claude-native', …)`; enviar o `id` exato no `model_override`. Registrar a edição no `apply.py` com `node --check`.
- [ ] T010 [P] [US1] Em `server/static/web-ui/assets/claudeNativeModels-*.js`, atualizar os rótulos de fallback para nomes com versão (só usados sem catálogo).
- [ ] T011 [US1] Tratar modelo negado pela conta: mensagem em português e retorno ao seletor sem sessão quebrada (FR-008), no `NewChatDialog-*.js` e, se preciso, em `harnesses/claude_native/main.py`.
- [x] T012 [US1] Em `tests/seletor-exato.sh`, caso do cenário 2 e 3 do quickstart: catálogo com 5.5 e 5.6 e linha local aceita; JSON local quebrado não derruba a lista.

## Phase 4: User Story 2 - Antigravity: família e esforço separados (P1)

**Meta**: Neon, Carbon, Helium, Hydrogen, Orchestrator e Claude do `agy` como famílias, com esforço separado.

**Teste independente**: criar sessão Carbon + High e confirmar `agy --model gemini-4-carbon-high`; Carbon sem XHigh.

- [x] T013 [US2] Em `NewChatDialog-*.js`, agrupar os modelos do `agy` por `vendor` e `family` e compor `<prefixo>-<esforço>` ao criar; família nova aparece sem mudar o repositório (FR-002).
- [x] T014 [US2] Em `index-*.js`, aplicar o mesmo agrupamento no seletor do campo de mensagem, mantendo a troca por `/model <id>` e a sincronização com o terminal da spec 001.
- [x] T015 [US2] Em `tests/seletor-exato.sh`, caso do cenário 5: derivação de `family`/`efforts` com a saída real de `agy models` e com uma família fictícia nova.

## Phase 5: User Story 3 - Esforço junto do modelo em qualquer harness (P1)

**Meta**: esforço na mesma tela, só com níveis válidos, na nova sessão e durante a conversa.

**Teste independente**: Opus 4.6 sem `xhigh`; sessão iniciada com `--effort`; troca no meio da conversa sem perder contexto.

- [x] T016 [US3] Em `NewChatDialog-*.js`, controle de esforço ao lado do modelo, filtrado por `ModelRow.efforts`, com `defaultEffort` pré-selecionado; oculto ou desabilitado com explicação curta quando `efforts` ausente (FR-005, FR-006).
- [ ] T017 [US3] Regra de rebaixamento: ao trocar de modelo, esforço fora de `efforts` cai para o maior nível válido mais próximo e a interface avisa (data-model.md, "Transições"). **Parcial:** a interface já zera o esforço que o novo modelo não aceita (`effortClearsOnModel`), agora com os níveis por modelo; não cai para o nível válido mais próximo nem avisa.
- [x] T018 [US3] Em `index-*.js` e no ramo `claude-native` de `runner/app.py` (conforme T003), trocar esforço em sessão ativa e refletir o valor realmente aplicado. **Feito sem código novo no runner:** o Claude reusa `effort_change` (injeta `/effort`); o Antigravity troca o esforço trocando para o id irmão pelo fluxo de modelo existente.
- [ ] T019 [US3] Em `tests/seletor-exato.sh`, caso do cenário 4: níveis por modelo, esforço rebaixado, `--effort` na criação. **Parcial:** `tests/seletor-exato.sh` cobre esforços por modelo e por família; falta o caso de rebaixamento e o de `--effort` na criação.

## Phase 6: User Story 4 - Harness e modelo no mesmo fluxo (P2)

**Meta**: mesmo componente para Claude, Antigravity e demais com catálogo.

**Teste independente**: alternar harness na nova sessão e ver modelo e esforço recarregados.

- [ ] T020 [US4] Em `NewChatDialog-*.js`, ao trocar de harness limpar modelo e esforço e recarregar o catálogo do harness no host; nunca aplicar a escolha anterior ao novo harness.
- [ ] T021 [P] [US4] Garantir que Codex, Pi e Devin usem o mesmo componente: exibem `efforts` quando a linha traz, senão comportam-se como hoje; harness sem catálogo mostra o motivo e permite criar com o padrão (FR-010, FR-011).
- [ ] T022 [US4] Desambiguar nomes iguais em harnesses diferentes (ex.: "Claude Opus 5.5 · Antigravity") conforme data-model.md.

## Phase 7: User Story 5 - Ver e trocar a escolha durante a conversa (P2)

**Meta**: seletor sempre mostra modelo, versão e esforço reais, e preserva a escolha ao bifurcar, trocar de host e retomar.

**Teste independente**: trocar durante a conversa, recusa com agente ocupado, sincronização após `/model` no terminal.

- [ ] T023 [US5] Em `index-*.js`, mostrar sempre `displayName` com versão e esforço em uso e recusar troca com agente ocupado ou aprovação pendente, mantendo o valor anterior (FR-007 a FR-009).
- [ ] T024 [US5] Carregar `reasoning_effort` junto de `model_override` nos fluxos de bifurcar ("Trocar de agente…") e de trocar de host, com aviso quando o destino não oferece a escolha (FR-013).
- [ ] T025 [US5] Em `tests/seletor-exato.sh`, casos dos cenários 6 a 8: troca em sessão, falha do catálogo com padrão ainda possível, bifurcação preservando a escolha.

## Phase 8: Polish e entrega

- [ ] T026 [P] Garantir textos novos em português do Brasil, coerentes com a tradução do `ia-wsl` (FR-014), e rodar `tests/seletor-exato.sh` junto de `tests/atualizacao.sh` (cenário 9, regressão: troca de agente, modos do Antigravity, ordenação, pt-BR).
- [ ] T027 Verificação real em cópia isolada com `claude --model claude-sonnet-5-6 --effort high` e `agy --model gemini-4-carbon-high` (quickstart, cenários 2 e 5); registrar evidência, medindo também SC-002 (até 5 interações para escolher harness, modelo, versão e esforço) e SC-004 (troca em sessão em até 10 s).
- [x] T028 [P] Atualizar `README.md`: tabela de mudanças, instruções de uso, arquivo `claude-models.json`, limitações e nova contagem de arquivos do patch (Constituição, "Documentação sincronizada").
- [ ] T029 Instalar no Omnigent real com `./instalar.sh` (só depois de T026 e T027), sem reiniciar serviços; o reinício fica a cargo do usuário fora do Omnigent.
- [ ] T030 PR de `feat/seletor-exato-modelos` para `dev`, depois `dev` para `main`.

## Dependências

- Setup (T001 a T003) → Foundational (T004 a T008) → histórias.
- US1, US2 e US3 só dependem do Foundational; US3 depende de T003 para T018.
- US4 depende de US1 a US3 (reusa o componente); US5 depende de US3.
- Polish (T026 a T030) depende das histórias desejadas.

## Estratégia

- **MVP**: Foundational + US1 (T001 a T012): Claude com versão exata, já resolve a queixa principal.
- Depois US2 e US3 (também P1), em seguida US4 e US5 (P2).
- Cada história termina com seu caso em `tests/seletor-exato.sh` passando em cópia isolada.

## Cobertura de requisitos

FR-001: T020 · FR-002: T005, T006, T013 · FR-003: T004, T009 · FR-004: T009, T023 · FR-005/006: T016 · FR-007 a FR-009: T018, T023 · FR-010/011: T021 · FR-012: T004 (catálogo da conta daquela máquina, já por host) · FR-013: T024 · FR-014: T026 · FR-015: T008 e demais registros no `apply.py`.


## Ajuste pedido após a instalação

- [x] T031 [US1] Em `harnesses/claude_native/main.py`, ordenar o catálogo por versão decrescente (FR-016), com caso em `tests/seletor-exato.sh`.
- [x] T032 Em `server/app.py`, servir os assets da interface com `no-cache` (FR-017).

## Phase 9: User Story 6 - Modelo e esforço na nova sessão, inclusive agentes (P1)

**Meta**: iniciar qualquer sessão já com harness, modelo e esforço escolhidos (FR-018, FR-019).

**Teste independente**: Polly com um modelo e um esforço; o envio leva os dois e a sessão os usa.

- [x] T033 [US6] Em `tests/seletor-exato.sh`, caso que falha hoje: a janela libera `model_override` e `reasoning_effort` para agente `claude-sdk` e não libera para harness sem catálogo.
- [x] T034 [US6] Em `NewChatDialog-*.js` (via `apply.py`), buscar o catálogo do `claude-sdk` para agentes não nativos e mostrar Models e Effort no editar do agente.
- [x] T035 [US6] No mesmo arquivo, incluir `model_override` e `reasoning_effort` no envio sob a mesma condição; descartar ambos ao trocar de SDK ou agente.
- [x] T036 [US6] No mesmo arquivo, mostrar o motivo quando o harness do agente não tem catálogo.
- [x] T037 [US6] No mesmo arquivo, trocar "Editar" por "Modelo e esforço" (FR-019).
- [x] T038 [US6] Verificar na tela real com o envio bloqueado (Claude Code, Antigravity, Polly, Debby) e com uma sessão Polly de verdade, conferindo modelo e esforço em uso.
- [x] T039 [US6] Rodar os dois testes, atualizar `README.md` e instalar com `./instalar.sh`.

**Dependências**: T033 → T034 → T035 → T036/T037 → T038 → T039. Tudo no mesmo arquivo, sem paralelismo.

**Evidência (T038)**: envio bloqueado em Polly e Debby levou `claude-sonnet-5-6` + `high`; sessão Polly real respondeu e o log do runner registrou `model_override=claude-sonnet-5-6` repassado ao harness. O esforço foi conferido no envio e no rótulo da sessão, não no pedido à API. A mensagem de SDK sem catálogo (T036) não foi vista na tela.
