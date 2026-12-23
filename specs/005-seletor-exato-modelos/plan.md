# Implementation Plan: Seletor Exato de Harness, Modelo, Versão e Esforço

**Branch**: `feat/seletor-exato-modelos` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## Summary

Hoje o catálogo do Claude chega à interface só com apelidos ("Opus", "Sonnet"), embora o CLI informe versão e esforços válidos, e o catálogo headless nem traz o 5.6. No Antigravity, modelo e esforço vêm misturados num id só. O plano: (1) nomear cada linha pela versão exata, (2) completar o catálogo do Claude com um arquivo local editável, (3) expor `efforts`/`family`/`vendor` em cada linha, derivando-os dos sufixos no `agy`, e (4) mostrar modelo e esforço como duas escolhas no seletor da nova sessão e do campo de mensagem. Tudo no patch atômico existente, reaproveitando rotas e eventos do Omnigent. Pesquisa em [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (patch e backend do Omnigent), JavaScript minificado (web UI), Bash
**Primary Dependencies**: apenas biblioteca padrão; sem dependências novas (Constituição)
**Storage**: arquivo local `~/.config/omnigent-personalizado/claude-models.json` (opcional, sem segredos); sem banco
**Testing**: cópia isolada do pacote: aplicação, `compile()`, `node --check`, `--revert`, teste real com `claude`/`agy` (ver [quickstart.md](./quickstart.md))
**Target Platform**: WSL 2 (Ubuntu), systemd de usuário
**Project Type**: patch sobre pacote instalado (Omnigent 0.26.0 + `agy` 1.6.x + Claude Code 2.1.x)
**Performance Goals**: catálogo na abertura do seletor sem travar a tela; troca em sessão ≤ 10 s (SC-004)
**Constraints**: patch tudo-ou-nada e reversível; coexistir com tradução pt-BR e `omnigent-uso`; textos em português
**Scale/Scope**: 2 harnesses completos (Claude, Antigravity); demais reusam o componente; ~10 modelos por harness

## Constitution Check

| Princípio | Status |
|---|---|
| I. Patch atômico e reversível | OK: novas edições entram em `apply.py` como substituições exatas (contagem 1), com backup `.orig-troca-agente` |
| II. Segurança e privacidade | OK: sem token nem chave; arquivo local só com ids públicos de modelo; escrita via `.tmp` + `os.replace()` |
| III. Compatibilidade 0.26.0 / `ia-wsl` | OK: aplicado depois da tradução; campos novos do catálogo são opcionais |
| IV. Verificação em cópia isolada | OK: ver quickstart; nada vai ao Omnigent de produção antes |
| V. SDD e simplicidade | OK: fluxo Spec Kit, branch `feat/*`; reaproveita rotas, frames e eventos (`model_change`, `effort_change`) |

Sem violações; tabela de complexidade não necessária. Reavaliado após o desenho: continua OK.

## Project Structure

### Documentation (this feature)

```text
specs/005-seletor-exato-modelos/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/model-catalog.md
├── checklists/requirements.md
└── tasks.md            # gerado por /speckit-tasks
```

### Source Code (repositório)

```text
patches/troca-agente/apply.py   # novas EDITS nos arquivos abaixo do pacote Omnigent
bin/                            # script que cria o claude-models.json inicial (se não existir)
instalar.sh                     # chama a criação do arquivo local
README.md                       # tabela de mudanças, uso, limitações, contagem de arquivos
tests/                          # verificação em cópia isolada
```

Arquivos do pacote Omnigent tocados pelo patch (por edição exata):

- `harnesses/claude_native/main.py`: `_claude_alias_row` / probe: `displayName` com versão, `efforts`, `family`, `vendor`; leitura e mesclagem do arquivo local.
- `host/connect.py` e `runner/model_option_routes.py`: ramo `antigravity-native` passa a derivar `family`/`efforts` dos sufixos; Claude repassa os campos novos.
- `server/static/web-ui/assets/NewChatDialog-*.js`, `index-*.js`: seletor de duas etapas (modelo e esforço) na nova sessão e no campo de mensagem; filtro de esforço por modelo; aviso ao rebaixar esforço.
- `server/static/web-ui/assets/claudeNativeModels-*.js`: rótulos de fallback.
- Fluxos de bifurcar/trocar de host: carregar `reasoning_effort` junto de `model_override`.

**Structure Decision**: sem arquivos novos dentro do pacote; só edições no `apply.py` e utilitários em `bin/`, como nas specs 001 a 004.

## Riscos e pontos a validar na implementação

- A troca de esforço do Claude no meio da conversa pode precisar do evento `effort_change` ou de `/effort` injetado no terminal; validar em cópia isolada.
- Código da interface é minificado: cada edição precisa de âncora única e `node --check`.
- O catálogo do CLI muda de versão para versão; a derivação do nome volta ao `displayName` do CLI quando não consegue extrair a versão.
- O arquivo local pode ficar desatualizado; mitigado por ser editável e pelo CLI ter prioridade quando traz o id.

## Adendo: US6 (modelo e esforço na nova sessão para agentes)

Pesquisa em [research.md](./research.md) §8. Só a interface muda, pelo mesmo `apply.py`, em `server/static/web-ui/assets/NewChatDialog-*.js`; sem arquivo novo no pacote, sem rota nova. Constituição I a V: sem mudança na avaliação.

1. Condição única "agente com catálogo" (não nativo e harness efetivo `claude-sdk`).
2. Buscar o catálogo do `claude-sdk` no host e usá-lo como lista de modelos e esforços.
3. Liberar `model_override` e `reasoning_effort` no envio sob essa condição.
4. Trocar o SDK ou o agente descarta modelo e esforço escolhidos.
5. Harness de agente sem catálogo: texto com o motivo, criação com o padrão.
6. Botão "Modelo e esforço" no lugar de "Editar".

**Verificação**: cópia isolada (apply, `node --check`, `--revert`); na tela real, interceptando o `POST /v1/sessions` para não criar sessão; e uma sessão Polly real para confirmar modelo e esforço em uso.

**Riscos**: código minificado; o Polly pode declarar modelo próprio no spec, e a verificação real confirma que a escolha da sessão prevalece; a escolha salva por agente não pode vazar para outro harness.
