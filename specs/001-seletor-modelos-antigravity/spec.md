# Feature Specification: Seletor de Modelos do Antigravity

**Feature Branch**: `feat/seletor-modelos-antigravity`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "no antigravity nao consegui selecionar o modelo que queremos usar / seria legal por exemplo no antigravity podermos escolher o neon, carbon, helium, hydrogen etc, igual ao claude"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Escolher o modelo do Antigravity ao abrir uma nova sessão (Priority: P1)

Ao abrir a janela de nova sessão (ou iniciar uma sessão do Antigravity em um host conectado), o usuário vê o seletor de modelos populado com os modelos reais disponíveis na conta do `agy` naquele host (como Gemini Neon, Gemini Carbon, Gemini Helium, Gemini Hydrogen, Orchestrator e Claude Opus/Sonnet, conforme retornados por `agy models`) e pode iniciar a sessão diretamente com o modelo escolhido.

**Why this priority**: É o ponto de entrada mais comum quando o usuário quer começar uma tarefa já usando um modelo específico (por exemplo, um modelo mais rápido ou mais capaz).

**Independent Test**: Abrir uma nova sessão escolhendo o agente Antigravity, selecionar um modelo diferente do padrão (ex.: Gemini Carbon (Medium)) na lista e confirmar que a sessão inicia no `agy` já usando esse modelo.

**Acceptance Scenarios**:

1. **Given** um host online com `agy` instalado e autenticado, **When** o usuário abre o diálogo de nova sessão e seleciona o agente Antigravity, **Then** o seletor de modelos exibe a lista de modelos retornada pelo `agy` daquele host (com nomes legíveis e agrupamento/esforço coerentes com o catálogo do `agy`).
2. **Given** a lista de modelos carregada no diálogo de nova sessão, **When** o usuário escolhe um modelo específico e cria a sessão, **Then** o processo do `agy` é iniciado com o modelo escolhido e a sessão exibe esse modelo no seletor.
3. **Given** um host onde `agy` não está disponível ou falha ao listar modelos, **When** a consulta de catálogo falha, **Then** a falha é tratada sem travar a interface e sem impedir criar uma sessão usando o modelo padrão do `agy`.

---

### User Story 2 - Trocar o modelo do Antigravity durante uma sessão aberta (Priority: P1)

Com uma sessão do Antigravity já em andamento, o usuário clica no seletor de modelo no campo de mensagem (igual ao Claude), vê os modelos disponíveis da sua conta do `agy`, escolhe outro modelo (por exemplo, de Gemini Neon para Gemini Carbon ou Claude Opus) e a sessão passa a responder usando o novo modelo sem reiniciar a conversa nem perder o contexto.

**Why this priority**: O usuário pediu explicitamente poder trocar o modelo do Antigravity da mesma forma que faz no Claude, inclusive em sessões criadas via bifurcação ("Trocar de agente…").

**Independent Test**: Em uma sessão ativa do Antigravity, abrir o menu de modelos no campo de mensagem, selecionar outro modelo, aguardar confirmação e verificar que o `agy` alternou o modelo ativo e que a próxima resposta mantém o contexto da conversa.

**Acceptance Scenarios**:

1. **Given** uma sessão ativa do Antigravity com o composer pronto, **When** o usuário abre o seletor de modelos no campo de mensagem, **Then** o menu lista todos os modelos disponíveis na conta do `agy` e destaca o modelo atual.
2. **Given** o seletor de modelos aberto em uma sessão ativa do Antigravity, **When** o usuário escolhe outro modelo (ex.: `Gemini Carbon (High)`), **Then** o `agy` em execução troca para o modelo selecionado em poucos segundos, o seletor passa a exibir o novo modelo e o contexto da conversa permanece intacto.
3. **Given** uma sessão do Antigravity cujo terminal está ocupado, iniciando ou aguardando uma resposta/aprovação do usuário, **When** o usuário tenta trocar o modelo, **Then** a troca é recusada com uma mensagem clara em português e o seletor mantém o modelo anterior (sem ficar dessincronizado).

---

### User Story 3 - Sincronizar o modelo exibido com o estado real do `agy` (Priority: P2)

Quando a sessão inicia com o modelo padrão do `agy` (sem seleção explícita) ou quando o usuário troca o modelo diretamente no terminal do `agy` (via `/model`), a interface web do Omnigent atualiza o seletor para refletir o modelo realmente ativo no `agy`.

**Why this priority**: Mantém a interface confiável como fonte única de verdade, evitando mostrar "modelo padrão" ou um modelo desatualizado após mudanças feitas no terminal.

**Independent Test**: Abrir uma sessão sem fixar modelo (ou executar `/model` no terminal da sessão) e verificar que o rótulo do modelo na interface web passa a refletir o modelo real exibido pelo `agy`.

**Acceptance Scenarios**:

1. **Given** uma sessão do Antigravity iniciada sem modelo explícito, **When** o `agy` termina de abrir, **Then** a interface passa a exibir o modelo real ativo no `agy`.
2. **Given** uma sessão ativa do Antigravity, **When** o usuário muda o modelo diretamente no terminal TUI do `agy`, **Then** o seletor da interface web atualiza automaticamente para o novo modelo.

---

### Edge Cases

- O usuário escolhe um modelo que possui níveis de esforço (ex.: `Low`, `Medium`, `High`, `XHigh`): o modelo e o esforço devem corresponder exatamente ao identificador aceito pelo `agy` (sem ambiguidade entre `Gemini Neon (High)` e `Gemini Neon (XHigh)`).
- O usuário tenta trocar para o mesmo modelo que já está ativo: a operação conclui com sucesso rapidamente sem erro nem efeitos colaterais.
- O usuário envia uma troca de modelo enquanto o `agy` exibe um cartão de aprovação pendente ou ainda está inicializando: a operação falha de forma limpa com erro explicativo e o valor salvo na sessão não fica inconsistente.
- Ao trocar de host ou reconectar uma sessão cujo modelo já foi escolhido: o `agy` no novo host é iniciado com `--model <id>` preservando a escolha do usuário.
- Se `agy models` demorar alguns segundos na primeira consulta (busca remota), a resposta é mantida em cache curto para evitar atraso ao reabrir o menu, sem impedir atualização quando o catálogo mudar.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O host daemon deve responder à consulta pré-lançamento de modelos (`host.model_options`) para o harness `antigravity-native`, listando os modelos reais retornados pelo CLI `agy` instalado no host.
- **FR-002**: O runner da sessão deve responder à rota de listagem de modelos da sessão (`GET /v1/sessions/{session_id}/model-options`) para sessões `antigravity-native`, retornando o mesmo catálogo estruturado com `id` e `displayName` (e, quando aplicável, esforço/variante).
- **FR-003**: A interface web deve habilitar o seletor de modelos para sessões `antigravity-native-ui`, tanto no diálogo de nova sessão quanto no campo de mensagem da sessão ativa, mantendo a opção "Trocar de agente…" já existente no menu do modelo.
- **FR-004**: Ao iniciar ou retomar uma sessão do Antigravity com `model_override` definido, o runner deve lançar o `agy` com o modelo correspondente (`--model <id>`).
- **FR-005**: Ao alterar o modelo durante uma sessão ativa do Antigravity (`PATCH /v1/sessions/{session_id}` com `model_override`), o servidor deve encaminhar a mudança ao runner, e o runner deve aplicar o modelo no `agy` em execução e confirmar a mudança.
- **FR-006**: Caso a aplicação do modelo no `agy` falhe (terminal ocupado, aprovação pendente, modelo indisponível ou timeout), o runner deve retornar erro claro e o servidor deve evitar deixar o seletor exibindo um modelo não aplicado.
- **FR-007**: O observador da sessão (`reader`) deve detectar o modelo ativo no `agy` e sincronizá-lo com a interface web (tanto no estado inicial quanto após trocas diretas no terminal).
- **FR-008**: Todas as alterações devem integrar `patches/troca-agente/apply.py` de forma atômica e totalmente reversível (`--revert`), preservando a compatibilidade com todas as demais personalizações do repositório e com a tradução pt-BR do `ia-wsl`.

### Key Entities

- **AntigravityModelOption**: Representação de um modelo selecionável no Omnigent (`id` exato aceito por `agy --model`, `displayName` legível, e metadados opcionais como `default` ou família/esforço).
- **SessionModelOverride**: Identificador de modelo persistido na sessão do Omnigent (`model_override`) e sincronizado com o estado ativo do processo `agy`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: No diálogo de nova sessão com Antigravity selecionado, 100% dos modelos listados por `agy models` ficam disponíveis para escolha na interface.
- **SC-002**: Uma sessão criada com modelo explícito inicia o `agy` diretamente no modelo escolhido em 100% dos testes.
- **SC-003**: Em uma sessão ativa do Antigravity, trocar de modelo pela interface web conclui e é confirmado no `agy` em menos de 10 segundos, mantendo o histórico da conversa.
- **SC-004**: Trocas feitas com o `agy` ocupado/aguardando aprovação são rejeitadas de forma segura sem corromper o prompt nem travar o terminal.
- **SC-005**: `apply.py --revert` restaura todos os arquivos modificados ao estado original idêntico ao backup.

## Assumptions

- O ambiente usa Omnigent `0.26.0` e `agy` CLI `1.6.x` autenticado na conta do usuário.
- Modelos disponíveis variam conforme a conta Google do usuário; por isso, a lista nunca deve ser fixa em código — deve vir dinamicamente do `agy`.
- O esforço de raciocínio do `agy` aparece acoplado aos IDs de `agy models` (ex.: `gemini-4-neon-high`, `gemini-4-neon-xhigh`, `claude-opus-5-5-medium`) ou separado via `--effort`; a fase de pesquisa técnica definirá a forma mais fiel e simples compatível com o picker existente do Omnigent.
