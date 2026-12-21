# Implementation Plan: Atualizar o patch sem estragar o original

**Branch**: `fix/backup-original` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

Em vez de aplicar o patch sobre o que já está no disco, escolher primeiro a **base** (o arquivo sem
patch) e sempre aplicar sobre ela.

## Technical Context

Python 3.12, só biblioteca padrão. Mudança em `patches/troca-agente/apply.py`; teste novo em
`tests/atualizacao.sh`. Omnigent 0.26.0.

## Desenho

**Arquivos `.py`**: o `RECORD` do pacote traz o hash do original.

| Arquivo atual | Cópia `.orig-troca-agente` | Ação |
|---|---|---|
| igual ao RECORD | qualquer | base = atual; regrava a cópia |
| diferente | igual ao RECORD | base = cópia |
| diferente | diferente ou ausente | aborta sem alterar nada e ensina a reinstalar |

**Arquivos da interface**: a tradução os altera, então não batem com o RECORD. O atual é
"já alterado" se contém algum texto que o patch insere; nesse caso base = cópia, que não pode conter
esses textos. Senão, base = atual. Uma repetição que escape disso é barrada pelo `node --check`,
que rejeita função declarada duas vezes.

- "ja aplicado" continua sendo impresso quando o resultado é igual ao atual (o IA-wsl depende disso).
- `--revert` percorre todas as cópias `.orig-troca-agente`, não só as da versão atual.
- Arquivo `.py` alterado à mão depois do patch é refeito a partir do original (igual a reinstalar).

## Constitution Check

| Princípio | Situação |
|---|---|
| I. Atômico e reversível | é o que se restaura | 
| II. Segurança | sem dados novos; escrita continua por `.tmp` |
| III. Compatibilidade | só 0.26.0 |
| IV. Cópia isolada | todos os testes em cópia do pacote oficial |
| V. SDD | este fluxo; PR para `dev` |
