#!/usr/bin/env bash
# Instala (ou reverte) as personalizacoes do Omnigent. Nao reinicia nada.
# Uso: ./instalar.sh             instala o patch, os scripts e as units
#      ./instalar.sh --reverter  desfaz o patch e desliga a instalacao de agentes pela interface
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
export PATH="$HOME/.local/bin:$PATH"
PKG="${OMNIGENT_PKG:-$(uv tool dir)/omnigent/lib/python3.12/site-packages/omnigent}"
[ -d "$PKG" ] || { echo "Omnigent nao encontrado em $PKG" >&2; exit 1; }

case "${1:-}" in
  --reverter) python3 -I patches/troca-agente/apply.py "$PKG" --revert
    rm -f "$HOME/.config/systemd/user/omnigent.service.d/harness-install.conf"
    rm -f "$HOME"/.config/systemd/user/omnigent-host-reload{,@}.service.d/so-login-novo.conf
    systemctl --user daemon-reload ;;
  "")
    python3 -I patches/troca-agente/apply.py "$PKG"
    BIN="$HOME/.local/bin"; UD="$HOME/.config/systemd/user"; mkdir -p "$BIN" "$UD"
    for f in bin/*; do
      d="$BIN/$(basename "$f")"
      if [ -f "$d" ] && ! cmp -s "$f" "$d"; then cp "$d" "$d.bak"; echo "backup: $d.bak"; fi
      install -m755 "$f" "$d"
    done
    install -m644 systemd/omnigent-*.{service,path} "$UD/"
    install -Dm644 -t "$UD/omnigent.service.d" systemd/omnigent.service.d/harness-install.conf
    for u in omnigent-host-reload omnigent-host-reload@; do
      install -Dm644 -t "$UD/$u.service.d" "systemd/$u.service.d/so-login-novo.conf"
    done
    # registra os logins atuais para o observador ja valer antes do proximo reinicio
    "$BIN/ia-wsl-host-reload" registrar
    for d in "$HOME"/.omnigent-*; do
      [ -f "$d/config.yaml" ] && "$BIN/ia-wsl-host-reload" registrar "${d##*/.omnigent-}"
    done
    "$BIN/ia-wsl-agy-token" || echo "aviso: nao foi possivel ligar o login do Antigravity" >&2
    "$BIN/ia-wsl-claude-modelos"
    systemctl --user daemon-reload ;;
  *) sed -n '2,4p' "$0"; exit 2 ;;
esac
echo "Pronto. Para valer, reinicie o Omnigent (derruba as sessoes abertas):"
echo "  systemctl --user restart omnigent.service omnigent-host.service 'omnigent-host@*.service'"
