#!/usr/bin/env bash
# Atualizar o patch precisa dar o mesmo resultado que instalar do zero. Roda so em copias.
# Uso: tests/atualizacao.sh [site-packages com o Omnigent 0.26.0 sem alteracoes]
# O patch vem depois da traducao pt-BR, que fica no IA-wsl (IAWSL=caminho, padrao ~/IA-wsl).
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
ORIG="${1:-}"
if [ -z "$ORIG" ]; then
  uv venv -q --python 3.12 "$T/venv" && uv pip install -q --python "$T/venv/bin/python" --link-mode copy omnigent==0.26.0 || exit 1
  ORIG="$T/venv/lib/python3.12/site-packages"
fi
NOVO="$PWD/patches/troca-agente/apply.py"; FALHAS=0
TRAD="${IAWSL:-$HOME/IA-wsl}/patches/omnigent-pt-br/apply.py"
mkdir -p "$T/base"; cp -r "$ORIG/omnigent" "$ORIG/omnigent-0.26.0.dist-info" "$T/base/"
python3 -I "$TRAD" "$T/base/omnigent" --display-name Teste >/dev/null || { echo "traducao falhou ($TRAD)" >&2; exit 1; }
ORIG="$T/base"
copia() { rm -rf "$T/$1"; mkdir -p "$T/$1"; cp -r "$ORIG/omnigent" "$ORIG/omnigent-0.26.0.dist-info" "$T/$1/"; }
aplica() { python3 -I "$1" "$T/$2/omnigent" "${@:3}" >"$T/log" 2>&1; }
igual() { diff -rq -x __pycache__ -x '*.sha-troca-agente' "$1" "$2" >/dev/null; }
so_codigo() { diff -rq -x __pycache__ -x '*troca-agente' "$1" "$2" >/dev/null; }
caso() { if [ "$1" = 0 ]; then echo "OK    $2"; else echo "FALHA $2"; FALHAS=1; fi; }

copia puro; copia novo; aplica "$NOVO" novo || { cat "$T/log"; exit 1; }

# 1. de cada versao publicada para a atual, e reverter
for c in $(git log --reverse --format=%h -- patches/troca-agente/apply.py); do
  git show "$c:patches/troca-agente/apply.py" > "$T/velho.py"
  copia a; aplica "$T/velho.py" a; aplica "$NOVO" a && igual "$T/novo" "$T/a"; caso $? "$c -> atual"
  aplica "$NOVO" a --revert; so_codigo "$T/puro" "$T/a"; caso $? "$c -> atual -> reverter"
done

# 2. versao futura, que muda um bloco inserido, por cima da atual
python3 -I - "$NOVO" "$T/futuro.py" <<'PY'
import sys; s=open(sys.argv[1]).read()
for a in ("def agy_permission_mode(pane: str)", "function OmniTrocaItem("):
    assert a in s; s=s.replace(a, a.replace("(", "_v2(", 1))
open(sys.argv[2],"w").write(s)
PY
copia f; aplica "$T/futuro.py" f; copia a; aplica "$NOVO" a; aplica "$T/futuro.py" a && igual "$T/f" "$T/a"; caso $? "atual -> futura"
aplica "$T/futuro.py" a --revert; so_codigo "$T/puro" "$T/a"; caso $? "futura -> reverter"

# 3. repetir nao muda nada
copia a; aplica "$NOVO" a; aplica "$NOVO" a && igual "$T/novo" "$T/a" && ! grep -q '^alterado' "$T/log"; caso $? "repetir: ja aplicado"

# 4. original contaminado: aborta sem tocar em nada
copia a; aplica "$NOVO" a; f=harnesses/antigravity_native/bridge.py
cp "$T/a/omnigent/$f" "$T/a/omnigent/$f.orig-troca-agente"; echo "# x" >> "$T/a/omnigent/$f"
rm -rf "$T/antes"; cp -r "$T/a" "$T/antes"; ! aplica "$NOVO" a && grep -q "reinstal" "$T/log" && igual "$T/antes" "$T/a"; caso $? "original contaminado"

# 5. Omnigent reinstalado com copias antigas sobrando
copia a; aplica "$NOVO" a; cp -r "$ORIG/omnigent/." "$T/a/omnigent/"
aplica "$NOVO" a && so_codigo "$T/novo" "$T/a"; caso $? "reinstalado -> aplicar"
cp -r "$ORIG/omnigent/." "$T/a/omnigent/"; aplica "$NOVO" a --revert; so_codigo "$T/puro" "$T/a"; caso $? "reinstalado -> reverter"
exit $FALHAS
