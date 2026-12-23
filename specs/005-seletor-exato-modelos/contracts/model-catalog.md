# Contrato: catálogo de modelos (host → interface)

**Feature**: `005-seletor-exato-modelos`

O contrato **estende** o que o Omnigent 0.26.0 já usa; campos novos são opcionais, então interface e rotas antigas continuam funcionando.

## Endpoints (já existentes, sem mudar rota)

| Uso | Rota / frame | Harness |
|---|---|---|
| Nova sessão (pré-lançamento) | frame do host `model_options` (`_handle_host_model_options`) | `claude-native`, `antigravity-native`, demais com catálogo |
| Sessão ativa | `GET /v1/sessions/{id}/claude-model-options`, `…/antigravity-model-options` | idem |

> **Como foi construído:** o único campo novo é `supportedReasoningEfforts: [{reasoningEffort}]`, já aceito pela interface. `family`, `vendor`, `efforts`, `defaultEffort` e `source` abaixo são o desenho original e não foram implementados.

## Resposta (desenho original)

```json
{
  "models": [
    {
      "id": "claude-sonnet-5-6",
      "model": "claude-sonnet-5-6",
      "displayName": "Sonnet 5.6",
      "family": "Sonnet",
      "vendor": "Anthropic",
      "efforts": ["low", "medium", "high", "xhigh", "max"],
      "defaultEffort": "high",
      "source": "local"
    },
    {
      "id": "gemini-4-carbon-high",
      "displayName": "Gemini Carbon",
      "family": "Gemini Carbon",
      "vendor": "Google",
      "efforts": ["low", "medium", "high"],
      "defaultEffort": "high"
    }
  ],
  "routable_models": ["claude-sonnet-5-6", "gemini-4-carbon-high"]
}
```

Regras:
- `id` é o valor que a interface devolve ao criar/trocar; para o `agy`, a interface monta `<prefixo>-<esforço>` a partir da linha escolhida e do esforço.
- `efforts` ausente ⇒ sem controle de esforço. `defaultEffort` ausente ⇒ a interface usa `high` se existir, senão o do meio.
- Campos desconhecidos são ignorados pela interface antiga (compatibilidade).
- Falha do catálogo ⇒ `status: failed` com `error` em português; a interface mantém o padrão do harness.

## Criação e troca

| Ação | Entrada | Efeito |
|---|---|---|
| Criar sessão | `model_override = id`, `reasoning_effort = effort` (Claude) | `claude --model <id> --effort <effort>` |
| Criar sessão `agy` | `model_override = <prefixo>-<effort>` | `agy --model <prefixo>-<effort>` |
| Trocar em sessão | `model_change` / `effort_change` (Claude); `/model <id>` injetado (agy) | confirmado pelo harness; recusa com mensagem se ocupado/aprovação pendente |

## Arquivo local (entrada opcional do catálogo Claude)

Ver [data-model.md](../data-model.md#arquivo-local-configomnigent-personalizadoclaude-modelsjson).
