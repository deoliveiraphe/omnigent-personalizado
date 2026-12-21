# Especificação: reconhecer o login do Antigravity em qualquer máquina

**Branch**: `fix/login-antigravity` | **Data**: 2026-12-21

## Problema
O `agy` 1.6.1 grava o login em `antigravity-oauth-token-unified`. O Omnigent 0.26.0 (e o `ia-wsl-login`) procuram `antigravity-oauth-token`. Numa máquina sem um atalho entre os dois, o Antigravity logado aparece como "não configurado" ("run omni setup on that machine").

## Requisitos
- FR-001: após `./instalar.sh`, o nome antigo aponta para o novo, tenha o login sido feito antes ou depois.
- FR-002: se o atalho for apagado (logout), é recriado no próximo início do host.
- FR-003: um arquivo real com o nome antigo nunca é alterado nem substituído.
- FR-004: nenhum token é lido, copiado ou registrado em log.

## Critério de sucesso
Numa máquina nova, instalar, fazer `agy login` e reiniciar o host basta para o Antigravity aparecer conectado.
