# Plano

Script `bin/ia-wsl-agy-token` (Bash): cria o link relativo `antigravity-oauth-token -> antigravity-oauth-token-unified` somente se o nome antigo não existir. O link pode ficar pendente até o login.

Chamado por `instalar.sh` e por `bin/ia-wsl-host-run` (sem interromper o host em caso de falha).

**Alternativa descartada**: alterar o pacote do Omnigent (dois arquivos) não corrigiria o `ia-wsl-login` e aumentaria o patch (Constituição, princípio V).

**Reversão**: o link é inofensivo e não é removido por `--reverter`.

**Nota**: o observador de credenciais do `ia-wsl` segue o nome antigo; após o primeiro login, reinicie o host.

**Teste**: HOME falso, sem tocar no login real (princípio IV).
