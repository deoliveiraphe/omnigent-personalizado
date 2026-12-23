# Data Model: Seletor Exato de Harness, Modelo, Versão e Esforço

**Feature**: `005-seletor-exato-modelos`

Não há banco novo. Os dados vivem no catálogo devolvido pelo host (já existente) e em um arquivo local editável.

## ModelRow (linha do catálogo, estende a existente)

> **Como foi construído:** o catálogo reaproveita o contrato que a interface já lê (`supportedReasoningEfforts`, como Codex e Devin). Não foram criados `family`, `vendor`, `defaultEffort` nem `source`: o agrupamento do Antigravity é derivado na interface pelo sufixo do id, e o padrão pré-selecionado é o "Padrão" do harness.

| Campo | Tipo | Origem | Regra |
|---|---|---|---|
| `id` | string | harness | Valor enviado ao `--model` / `/model`. Imutável. |
| `model` | string | harness | Id resolvido (ex.: `claude-sonnet-5-5`). |
| `displayName` | string | derivado | Nome com versão explícita ("Sonnet 5.5"). Nunca só o apelido quando houver mais de uma versão. |
| `family` | string | derivado | Agrupador (Sonnet, Opus, Neon, Carbon…). |
| `vendor` | string | derivado | Fornecedor para agrupar na lista (Anthropic, Google…). |
| `efforts` | string[] \| ausente | CLI (`supportedEffortLevels`) ou sufixos do id (`agy`) | Níveis válidos. Ausente = sem suporte a esforço. |
| `defaultEffort` | string \| ausente | derivado | Nível pré-selecionado; padrão: `high` se existir, senão o do meio. |
| `source` | `cli` \| `local` | derivado | `local` = veio do arquivo editável. |

## Regras de derivação

- **Claude**: `displayName` = família + versão tirada de `resolvedModel` (`claude-<familia>-<maj>-<min>` → "Familia maj.min"); versão ausente mantém o nome do CLI.
- **Antigravity**: `family` = nome da família sem o esforço; `efforts` = sufixos `low|medium|high|xhigh` achados entre os ids com o mesmo prefixo; ids sem sufixo (Orchestrator) não têm `efforts`.
- **Mesmo nome em harnesses diferentes**: `displayName` ganha o harness de origem quando há colisão na mesma lista (ex.: "Claude Opus 5.5 · Antigravity").

## Arquivo local `~/.config/omnigent-personalizado/claude-models.json`

```json
{
  "models": [
    { "id": "claude-opus-5-6", "displayName": "Opus 5.6", "family": "opus" }
  ]
}
```

- Campos obrigatórios: `id`. Opcionais: `displayName`, `family`, `efforts`.
- `efforts` omitido herda os da família já presente no catálogo do CLI.
- Linha cujo `id` já vem do CLI é ignorada. JSON inválido é ignorado com aviso no log, sem quebrar o catálogo.
- Criado pela instalação só se não existir (nunca sobrescrito). Sem segredos.

## Escolha da sessão

Par guardado na sessão: `model_override` (já existente, `id` exato) + `reasoning_effort` (já existente). Para o `agy`, o esforço é parte do `id`; a interface compõe `<prefixo>-<esforço>`.

## Transições

- Trocar de modelo: se o esforço atual não está em `efforts` do novo, cai para o maior nível válido mais próximo e a interface avisa.
- Trocar de harness: limpa modelo e esforço e recarrega o catálogo do harness no host.
