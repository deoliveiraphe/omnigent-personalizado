# Plano

`bin/ia-wsl-host-reload`: `registrar <perfil>` grava quais logins existem (chamado por `ia-wsl-host-run`); `verificar <perfil>` reinicia a unit do host só se surgiu um login que não estava registrado.

Drop-ins em `omnigent-host-reload.service.d/` e `omnigent-host-reload@.service.d/` trocam o reinício incondicional pela verificação. `./instalar.sh --reverter` remove os drop-ins.

**Teste**: HOME falso e `systemctl` falso (princípio IV).
