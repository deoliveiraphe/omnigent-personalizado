# Research: Seletor Exato de Harness, Modelo, Versão e Esforço

**Feature**: `005-seletor-exato-modelos` | **Date**: 2026-12-23
**Alvo**: Omnigent `0.26.0`, Claude Code `2.1.351`, `agy` `1.6.3`

## 1. Como o Claude é listado hoje (causa do problema)

- **Achado**: o Omnigent já consulta o catálogo real do CLI (`probe_claude_model_options` em `harnesses/claude_native/main.py`, via resposta `model-catalog` do modo stream-json) e o host o serve em `_handle_host_model_options` (`host/connect.py`). A janela de nova sessão já o consome (`da(G, 'claude-native', …)`). O catálogo traz, por modelo, `value`, `resolvedModel`, `description` ("Sonnet 5.5 · …") e `supportedEffortLevels`.
- **Medição nesta máquina**: o catálogo devolve apenas os apelidos `opus`, `fable`, `sonnet`, `haiku` (+ `claude-opus-4-6` fixado), com `displayName` genérico ("Opus", "Sonnet"). A versão só aparece em `description` e em `resolvedModel`, e a interface mostra só o `displayName`.
- **Lacuna 2**: o picker do terminal (`/model`) lista também Opus 5.6, Sonnet 5.6, Fable 5.1, Haiku 4.5, Sonnet 5, Opus 5, Fable 5, Opus 4.8/4.7/4.6, mas o catálogo headless não devolve Opus 5.6 nem Sonnet 5.6. O `claude` aceita o id exato em `--model`.
- **Decisão**:
  1. Nomear cada linha pela versão exata, derivada de `resolvedModel` (ex.: `claude-sonnet-5-5` → "Sonnet 5.5"), nunca só o apelido. O `id` enviado ao `--model` continua o do CLI.
  2. Complementar o catálogo do CLI com um **arquivo editável no host**, `~/.config/omnigent-personalizado/claude-models.json`, criado na instalação com as versões confirmadas no picker (inclui 5.6). Uma linha do arquivo só entra se o id ainda não vier do CLI; os esforços dela herdam os da família quando omitidos. Sem rede, sem token, sem lista fixa no repositório.
- **Alternativas rejeitadas**:
  - API `/v1/models`: exige chave de API; o login OAuth do Claude Code não serve e guardar chave fere a Constituição II.
  - Varrer binário/histórico atrás de ids: frágil, pode mostrar modelo que a conta não tem.
  - Lista fixa no repositório: fica desatualizada (é o problema atual).

## 2. Esforço no Claude

- **Achado**: cada linha do catálogo traz `supportedEffortLevels` (ex.: Opus 4.6 = low, medium, high, max; 5.x = low a max, com xhigh). O Omnigent já aceita `--effort` e o evento `effort_change`, e guarda `reasoning_effort` na sessão.
- **Decisão**: propagar `supportedEffortLevels` para a linha do catálogo como `efforts` e usar o seletor de esforço já existente na sessão, filtrado por esses níveis. Modelo sem esforço (`supportsEffort` falso) oculta o controle.
- **Validado (T003)**: o Omnigent trata `effort_change` do Claude injetando `/effort` no terminal e espelha mudanças feitas lá; nenhum código novo foi necessário para trocar o esforço no meio da conversa.
- **Achado de implementação**: a lista de esforços do Claude na interface era fixa (`vg`/`vf`); agora usa os níveis de cada modelo (`gt`/`od`), com a lista fixa como fallback.

## 3. Antigravity: esforço separado do modelo

- **Achado**: `agy models` devolve ids com o esforço embutido no sufixo (`gemini-4-carbon-high`, `…-xhigh`, `…-medium`, `…-low`; `claude-opus-5-5-high`), e as famílias Orchestrator (Neon/Carbon) não têm sufixo. O `/model` do `agy` mostra família e um controle de esforço separado (print do usuário: low, medium, high, xhigh).
- **Decisão**: a partir do catálogo atual (spec 001), derivar `family`, `effort` e `efforts` por regra: remover o sufixo `-(low|medium|high|xhigh)` do id; agrupar ids com o mesmo prefixo; o esforço de cada família é o conjunto de sufixos encontrados. Família nova ou esforço novo aparece sozinho. O id final enviado ao `--model` / `/model` continua `<prefixo>-<esforço>`.
- **Alternativa rejeitada**: tabela fixa de famílias, que quebraria com famílias novas (requisito FR-002).

## 4. Interface

- **Achado**: o seletor da nova sessão e o do campo de mensagem são código minificado (`NewChatDialog-*.js`, `index-*.js`) já editado pelo patch (spec 001). Há uma lista estática `claudeNativeModels-*.js` (fable, opus, sonnet, sonnet_5, haiku) usada como rótulo de apelidos.
- **Decisão**: um único componente de duas etapas dentro do seletor atual: lista de **modelos/versões** (agrupada por fornecedor ou família) e, ao lado, **esforço** com os níveis da linha escolhida. Reutilizar `efforts` quando a linha o traz; sem `efforts`, esconder o controle. Atualizar a lista estática só como fallback de rótulo.
- **Harness**: a escolha de harness já existe como seletor de agente da nova sessão; a história 4 reusa esse seletor e recarrega o catálogo do harness no host (já feito por `da(G, harness, …)`).

## 5. Demais harnesses (Codex, Pi, Devin…)

- Já expõem catálogo pelo mesmo caminho (`da(G, 'codex-native' | 'pi-native' | 'devin-native', …)`). O componente novo exibe `efforts` quando a linha traz e se comporta como hoje quando não traz. Nenhum catálogo novo é criado (fora do escopo).

## 6. Preservação e falhas

- Falha do catálogo: manter o último catálogo em cache (TTL existente) e permitir criar com o padrão; erro em português.
- Esforço incompatível ao trocar de modelo: cair para o maior nível válido mais próximo e avisar (regra no componente de interface).
- Bifurcação e troca de host já carregam `model_override`; passa a carregar também o esforço.

## 7. Verificação

- Em cópia isolada do pacote (Constituição IV): aplicar, `compile()`/`node --check`, `--revert` devolve os originais, e teste real com `claude --model claude-sonnet-5-6 --effort high` e `agy --model gemini-4-carbon-high`.

## 8. Modelo e esforço para agentes na nova sessão (US6)

- **Achado**: o envio (`POST /v1/sessions` em `NewChatDialog-*.js`) já monta `model_override` (`P`) e `reasoning_effort` (`ce`), mas só quando o agente tem `modelPicker`, é Codex/Devin/Pi nativo ou está em modo sandbox. Para Polly/Debby (harness `claude-sdk`) os dois saem vazios e o "Editar" só lista o SDK.
- **Achado**: o host já responde `/harnesses/claude-sdk/model-options` com as 13 versões e os esforços de cada uma. O runner repassa o esforço da sessão a cada turno (`_turn_reasoning`) e o `claude_sdk_executor` o aplica (`options_kwargs["effort"]`).
- **Achado**: `codex` e `antigravity` (SDK) respondem "unsupported" e `pi` devolve lista vazia.
- **Decisão**: mudança só na interface. Quando o agente não é nativo e o harness efetivo é `claude-sdk`, a janela busca o catálogo, mostra Models e Effort no "Editar" (abaixo do SDK) e inclui os dois no envio. Demais harnesses de agente mostram o motivo e criam com o padrão. Sem mudança no servidor.
- **Decisão (FR-019)**: o link "Editar" vira um botão visível "Modelo e esforço" nas linhas que têm essas opções; clicar na linha continua só selecionando o harness.
- **Alternativa rejeitada**: fazer o clique na linha abrir o submenu, que mudaria o gesto já usado para trocar de harness.
- **Escopo confirmado pelo usuário**: a escolha vale só para o agente principal; subagentes mantêm a própria configuração.
