# Especificação: o host não pode reiniciar quando o token se renova

**Data**: 2026-12-21

## Problema
Os observadores `omnigent-host-reload*.path` reiniciam o host a cada gravação do arquivo de login. A renovação automática do token (Claude, agy) grava o arquivo, o host reinicia e todos os runners morrem: "Runner disconnected unexpectedly".

## Requisitos
- FR-001: renovação de um login que já existia não reinicia o host.
- FR-002: um login novo (ausente quando o host subiu) reinicia o host, como antes.
- FR-003: na dúvida (sem registro do estado inicial), não reiniciar.
- FR-004: o conteúdo dos tokens não é lido.

## Limitação aceita
Após logout, a interface só percebe no próximo reinício do host.
