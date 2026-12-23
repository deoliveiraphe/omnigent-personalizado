# Feature Specification: Seletor Exato de Harness, Modelo, Versão e Esforço

**Feature Branch**: `feat/seletor-exato-modelos`

**Created**: 2026-12-23

**Status**: Draft

**Input**: User description: "Ao iniciar uma nova sessão no Omnigent não conseguimos escolher exatamente qual modelo queremos. No Claude só dá para escolher Sonnet ou Opus, mas não a versão exata (Sonnet 5.5 ou 5.6, Opus 5.6, Haiku 5.5 etc.). O mesmo vale para os outros harnesses: no Antigravity não dá para escolher entre Neon, Hydrogen e os novos Carbon ou Helium. Quero poder escolher exatamente o harness, o modelo, a versão e o esforço (effort)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Escolher modelo exato e versão do Claude (Priority: P1)

Ao abrir a janela de nova sessão com o agente Claude, o usuário vê a lista dos modelos reais da conta, por versão (por exemplo Sonnet 5.5, Opus 5.5, Haiku 5.5 e as versões mais novas que a conta oferecer), e não apenas os apelidos genéricos "Sonnet" e "Opus". Ele escolhe uma versão específica e a sessão inicia exatamente nela.

**Why this priority**: É a queixa principal e o harness mais usado. Hoje um apelido genérico pode apontar para uma versão diferente da desejada sem o usuário perceber.

**Independent Test**: Criar uma sessão Claude escolhendo uma versão que não seja a mais nova (ex.: Sonnet 5.5 quando existir 5.6) e confirmar, no seletor e na própria sessão, que o modelo ativo é exatamente aquele.

**Acceptance Scenarios**:

1. **Given** um host com Claude conectado, **When** o usuário abre o seletor de modelo na nova sessão, **Then** vê cada família com todas as suas versões disponíveis, cada uma com nome legível e versão explícita.
2. **Given** o usuário escolheu "Opus 5.6", **When** a sessão inicia, **Then** o modelo ativo é Opus 5.6 e o seletor exibe esse nome completo, nunca um apelido genérico.
3. **Given** uma versão aparece na lista mas a conta não tem acesso a ela, **When** o usuário tenta iniciar, **Then** recebe uma mensagem clara em português e pode escolher outra, sem a sessão ficar quebrada.

---

### User Story 2 - Escolher modelo e esforço exatos no Antigravity (Priority: P1)

Ao criar sessão com o Antigravity, o usuário escolhe entre todas as famílias que a conta oferece (Neon, Carbon, Helium, Hydrogen, Orchestrator, Claude etc.), inclusive as que acabaram de ser lançadas, e define o esforço (Low, Medium, High, XHigh) como uma escolha separada e visível, sem precisar adivinhar o nome completo do modelo.

**Why this priority**: O usuário relatou não conseguir escolher entre as famílias novas. O catálogo já existe (spec 001), mas modelo e esforço vêm misturados num só nome, e a nova sessão precisa mostrá-los de forma clara.

**Independent Test**: Criar sessão Antigravity escolhendo "Carbon" com esforço "High" e confirmar que o `agy` abriu exatamente nesse par, e que uma família nova que passe a existir aparece sem alterar o repositório.

**Acceptance Scenarios**:

1. **Given** uma conta com Neon, Carbon, Helium e Hydrogen, **When** o usuário abre o seletor, **Then** todas aparecem, agrupadas por fornecedor, com os esforços disponíveis de cada uma.
2. **Given** uma família que só oferece Low, Medium e High, **When** o usuário a seleciona, **Then** o esforço XHigh não é oferecido.
3. **Given** a conta ganha uma família nova, **When** o usuário abre o seletor de novo, **Then** ela aparece sem nenhuma alteração manual.

---

### User Story 3 - Escolher o esforço junto com o modelo, em qualquer harness (Priority: P1)

Em todo harness que aceita esforço de raciocínio, o usuário define o esforço na mesma tela em que escolhe o modelo, tanto ao criar a sessão quanto durante a conversa. Só os níveis válidos para o modelo escolhido são oferecidos.

**Why this priority**: O pedido cita explicitamente "o effort". Sem isso, a escolha exata fica pela metade.

**Independent Test**: Para cada harness com suporte, escolher um modelo, um esforço e criar a sessão; conferir que ambos valem na sessão. Trocar o esforço no meio da conversa sem perder o contexto.

**Acceptance Scenarios**:

1. **Given** um modelo que aceita vários níveis de esforço, **When** o usuário o seleciona, **Then** vê só os níveis suportados por ele e um nível padrão pré-selecionado.
2. **Given** um modelo sem suporte a esforço, **When** o usuário o seleciona, **Then** o controle de esforço fica oculto ou desabilitado, com explicação curta.
3. **Given** uma sessão em andamento, **When** o usuário troca o esforço, **Then** a mudança vale a partir da próxima resposta, o contexto permanece e o seletor mostra o valor real.

---

### User Story 4 - Escolher o harness e o modelo no mesmo fluxo (Priority: P2)

Na nova sessão, o usuário escolhe harness, modelo, versão e esforço em sequência numa só tela, com a mesma aparência e o mesmo comportamento para Claude, Antigravity e os demais harnesses que o Omnigent já lista. Mudar o harness recarrega a lista de modelos daquele harness naquele host.

**Why this priority**: Dá consistência e cumpre o pedido de "escolher exatamente o harness". Depende das histórias 1 a 3.

**Independent Test**: Alternar entre harnesses na tela de nova sessão e confirmar que a lista de modelos e esforços muda para cada um, e que a sessão criada reflete as quatro escolhas.

**Acceptance Scenarios**:

1. **Given** vários harnesses instalados, **When** o usuário troca de harness na nova sessão, **Then** modelo, versão e esforço são recarregados e a escolha anterior não é aplicada ao novo harness.
2. **Given** um harness sem catálogo de modelos acessível, **When** é selecionado, **Then** a tela informa o motivo e permite criar a sessão com o modelo padrão dele.

---

### User Story 5 - Ver e trocar a escolha exata durante a conversa (Priority: P2)

No campo de mensagem, o seletor mostra sempre modelo, versão e esforço exatos em uso, e permite trocá-los sem reiniciar a conversa, também em sessões bifurcadas via "Trocar de agente…".

**Why this priority**: Evita que a interface mostre algo diferente do que está rodando e dá o mesmo controle depois da sessão iniciada.

**Independent Test**: Em sessão ativa, trocar modelo e esforço e conferir que a próxima resposta usa o novo par e que a interface não fica dessincronizada. Repetir após mudança feita no terminal.

**Acceptance Scenarios**:

1. **Given** uma sessão ativa, **When** o usuário escolhe outra versão do mesmo harness, **Then** a troca é aplicada e confirmada na interface.
2. **Given** o agente ocupado ou aguardando aprovação, **When** o usuário tenta trocar, **Then** a troca é recusada com mensagem clara e o seletor mantém o valor anterior.
3. **Given** o modelo foi mudado direto no terminal do agente, **When** a interface sincroniza, **Then** o seletor passa a mostrar o valor real.

---

### User Story 6 - Iniciar já com modelo e esforço, inclusive em agentes personalizados (Priority: P1)

Na nova sessão, antes da primeira mensagem, o usuário escolhe o harness ou o agente (Polly, Debby ou outro personalizado) e, para qualquer um deles, o modelo e o esforço. Hoje Claude e Antigravity só oferecem isso atrás do link "Editar", e os agentes só deixam trocar o harness.

**Independent Test**: Escolher Polly, um modelo e um esforço, enviar a primeira mensagem e confirmar que a sessão começou com os dois.

**Acceptance Scenarios**:

1. **Given** um agente cujo harness tem catálogo, **When** o usuário o edita na nova sessão, **Then** vê harness, modelo e esforço, e a sessão é criada com os três.
2. **Given** o usuário troca o harness do agente, **When** o novo harness é aplicado, **Then** modelo e esforço são recarregados e a escolha anterior é descartada.
3. **Given** um harness sem catálogo, **When** selecionado, **Then** aparece o motivo e a sessão pode ser criada com o padrão.
4. **Given** um harness ou agente na lista, **When** o usuário o aponta ou clica, **Then** percebe sem procurar que ali se escolhe modelo e esforço.

### Edge Cases

- O catálogo demora ou falha: a tela não trava, usa o último catálogo conhecido quando houver, avisa que pode estar desatualizado e sempre permite criar a sessão com o padrão do harness.
- Uma versão foi descontinuada depois de a sessão ser criada: a sessão continua aberta e o seletor mostra o nome real, com aviso se ela não puder mais ser reaplicada.
- Duas contas do Claude no mesmo computador (cada uma é uma máquina): cada uma mostra o catálogo da própria conta.
- Mesmo nome de família em harnesses diferentes (ex.: Claude Opus no Claude e no Antigravity): o nome mostra o harness de origem para não haver ambiguidade.
- Esforço escolhido incompatível com o modelo ao trocar de modelo: o esforço cai para o maior nível válido mais próximo e o usuário é avisado.
- Sessão retomada ou movida para outro host: modelo, versão e esforço escolhidos são preservados; se o novo host não os oferecer, o usuário é avisado e escolhe outro.
- Harness sem nenhum suporte a escolha de modelo: o controle aparece desabilitado com explicação, sem prometer o que não existe.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Na nova sessão, o usuário MUST poder escolher o harness, o modelo, a versão e o esforço, nessa ordem, na mesma tela.
- **FR-002**: A lista de modelos de cada harness MUST vir do que a conta e o host realmente oferecem no momento, sem lista fixa que possa ficar desatualizada, e novas versões ou famílias MUST aparecer sem alterar este repositório.
- **FR-003**: Cada opção de modelo MUST mostrar nome legível com versão explícita (ex.: "Sonnet 5.5"), nunca só um apelido genérico quando houver mais de uma versão.
- **FR-004**: O sistema MUST iniciar a sessão exatamente com o modelo e a versão escolhidos, e o modelo ativo mostrado na interface MUST ser o realmente em uso.
- **FR-005**: O esforço MUST ser uma escolha separada do modelo, oferecendo só os níveis válidos para o modelo selecionado, com um padrão pré-selecionado.
- **FR-006**: Para modelos sem suporte a esforço, o controle MUST ficar oculto ou desabilitado com explicação curta.
- **FR-007**: O usuário MUST poder trocar modelo, versão e esforço durante uma sessão ativa, sem reiniciar a conversa nem perder o contexto, e a interface MUST refletir o valor realmente aplicado.
- **FR-008**: Se a troca não puder ser aplicada (agente ocupado, aprovação pendente, modelo indisponível ou tempo esgotado), o sistema MUST recusar com mensagem clara em português e manter o seletor no valor anterior.
- **FR-009**: Mudanças feitas diretamente no terminal do agente MUST ser refletidas no seletor da interface.
- **FR-010**: Claude e Antigravity MUST ter a escolha exata completa. Os demais harnesses que já expõem catálogo MUST usar o mesmo componente. Os que não expõem MUST mostrar o controle desabilitado com explicação.
- **FR-011**: Falha ao obter o catálogo MUST NOT impedir a criação da sessão com o modelo padrão do harness, e a falha MUST ser comunicada ao usuário.
- **FR-012**: Para harnesses com várias contas, o catálogo MUST ser o da conta daquela máquina.
- **FR-013**: A escolha do usuário MUST ser preservada ao bifurcar via "Trocar de agente…", ao trocar de host e ao retomar a sessão, com aviso se o destino não a oferecer.
- **FR-014**: Textos novos da interface MUST estar em português do Brasil, coerentes com a tradução existente.
- **FR-015**: Tudo MUST ser entregue dentro do patch atômico e reversível do repositório (Princípios I a IV da constituição), sem dependências novas, preservando as demais personalizações (troca de agente, seletor e modos do Antigravity, tradução pt-BR).

- **FR-016**: A lista de modelos do Claude MUST ser ordenada por versão, da maior para a menor; na mesma versão, Opus, Sonnet, Haiku e Fable. Linhas sem versão ficam no fim.

- **FR-017**: Depois de instalar ou atualizar o patch, o navegador MUST carregar a interface nova sem limpeza manual de cache (a partir da primeira limpeza após esta mudança).

- **FR-018**: A nova sessão MUST permitir escolher modelo e esforço também para agentes (Polly, Debby e personalizados) cujo harness tenha catálogo. A escolha vale para o agente principal; os subagentes mantêm a configuração própria.
- **FR-019**: O acesso a modelo e esforço na nova sessão MUST ser evidente em cada linha de harness ou agente, sem depender de um link discreto.

### Key Entities

- **Harness**: o agente que executa a sessão (Claude, Antigravity etc.); tem um conjunto de modelos próprio em cada host.
- **Modelo**: família oferecida por um harness (ex.: Sonnet, Neon), com nome legível e fornecedor.
- **Versão do modelo**: edição exata de uma família (ex.: 5.5, 5.6), a granularidade em que o usuário decide.
- **Esforço**: nível de raciocínio (ex.: Low a XHigh), com conjunto válido que depende do modelo e do harness.
- **Catálogo**: lista de harness, modelo, versão e esforços válidos que a conta e o host oferecem agora.
- **Escolha da sessão**: o par exato (modelo+versão, esforço) guardado na sessão e mostrado no seletor.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Em 100% das sessões novas de Claude e Antigravity, o modelo, a versão e o esforço mostrados na interface coincidem com os que o agente realmente usa.
- **SC-002**: O usuário escolhe harness, modelo, versão e esforço e inicia a sessão em até 5 interações (cliques) na tela de nova sessão.
- **SC-003**: Uma versão ou família nova que a conta passe a oferecer aparece no seletor na abertura seguinte, sem nenhuma mudança neste repositório.
- **SC-004**: Trocar modelo ou esforço numa sessão ativa leva até 10 segundos em condições normais e preserva 100% do contexto da conversa.
- **SC-005**: Em 100% das falhas (catálogo indisponível, modelo negado, agente ocupado), o usuário vê mensagem clara em português e consegue seguir, sem sessão travada nem seletor errado.
- **SC-006**: Reverter o patch devolve todos os arquivos ao estado original e as personalizações anteriores continuam funcionando.

## Assumptions

- O Claude Code e o `agy` aceitam o modelo por identificador exato e o esforço por nível; o catálogo do `agy` vem do próprio comando de listagem e o do Claude virá do que a conta oferece. Se o Claude não expuser uma listagem completa, a spec aceita montar a lista a partir das fontes disponíveis da conta, sem lista fixa dentro do repositório. Isso será resolvido na fase de pesquisa do plano.
- Os demais harnesses (Codex, OpenCode, Pi, Qwen etc.) entram só até onde já expõem catálogo no Omnigent; criar catálogo para os que não têm está fora do escopo.
- O esforço do Claude vale para os níveis que ele aceita (low a max), e o do Antigravity vem embutido no identificador do modelo, mas a interface o apresenta como escolha separada.
- A interface é a web do Omnigent 0.26.0 já traduzida pelo `ia-wsl`; não há mudança no servidor além do que o patch já altera.
- Sessões já existentes continuam funcionando e passam a mostrar o nome exato do modelo quando ele puder ser determinado.
- Fica fora do escopo escolher modelo por mensagem individual, definir preferências padrão por projeto e mexer em preços ou limites de uso.
