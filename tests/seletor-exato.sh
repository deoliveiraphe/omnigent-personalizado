#!/usr/bin/env bash
# Seletor exato de harness, modelo, versao e esforco (spec 005). Roda so em copias.
# Uso: tests/seletor-exato.sh [site-packages com o Omnigent 0.26.0 sem alteracoes]
# O patch vem depois da traducao pt-BR, que fica no IA-wsl (IAWSL=caminho, padrao ~/IA-wsl).
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
ORIG="${1:-}"
if [ -z "$ORIG" ]; then
  uv venv -q --python 3.12 "$T/venv" && uv pip install -q --python "$T/venv/bin/python" --link-mode copy omnigent==0.26.0 || exit 1
  ORIG="$T/venv/lib/python3.12/site-packages"
fi
PY="${PYTHON:-python3}"; [ -x "$T/venv/bin/python" ] && PY="$T/venv/bin/python"; [ -x "$ORIG/../../../bin/python" ] && PY="$ORIG/../../../bin/python"
NOVO="$PWD/patches/troca-agente/apply.py"; FALHAS=0
TRAD="${IAWSL:-$HOME/IA-wsl}/patches/omnigent-pt-br/apply.py"
mkdir -p "$T/base"; cp -r "$ORIG/omnigent" "$ORIG/omnigent-0.26.0.dist-info" "$T/base/"
python3 -I "$TRAD" "$T/base/omnigent" --display-name Teste >/dev/null || { echo "traducao falhou ($TRAD)" >&2; exit 1; }
copia() { rm -rf "$T/$1"; mkdir -p "$T/$1"; cp -r "$T/base/omnigent" "$T/base/omnigent-0.26.0.dist-info" "$T/$1/"; }
caso() { if [ "$1" = 0 ]; then echo "OK    $2"; else echo "FALHA $2"; FALHAS=1; fi; }

copia puro; copia a
python3 -I "$NOVO" "$T/a/omnigent" >"$T/log" 2>&1; caso $? "aplicar (compile e node --check)"
python3 -I "$NOVO" "$T/a/omnigent" >"$T/log" 2>&1 && ! grep -q '^alterado' "$T/log"; caso $? "repetir: ja aplicado"
python3 -I "$NOVO" "$T/a/omnigent" --revert >/dev/null 2>&1
diff -rq -x __pycache__ -x '*troca-agente' "$T/puro/omnigent" "$T/a/omnigent" >/dev/null; caso $? "reverter devolve o original"
python3 -I "$NOVO" "$T/a/omnigent" >/dev/null 2>&1

# Catalogo do Claude: nome com versao, esforcos, arquivo local (US1, FR-002, FR-003, FR-005)
cat > "$T/local.json" <<'JSON'
{"models":[{"id":"claude-opus-5-6"},{"id":"claude-sonnet-5-6"},{"id":"claude-opus-4-8","efforts":["low","high"]},{"id":"claude-sonnet-5-5"}]}
JSON
echo '{quebrado' > "$T/ruim.json"
cat > "$T/claude.py" <<'PYT'
import sys, os
sys.path.insert(0, sys.argv[1])
from omnigent.harnesses.claude_native import main as m
ef = lambda r: [e["reasoningEffort"] for e in r.get("supportedReasoningEfforts", [])]
cli = lambda a, mod, lv, sup=True: {"value": a, "resolvedModel": mod, "supportsEffort": sup, "supportedEffortLevels": lv}
row = m._claude_alias_row("sonnet", {"model": "claude-sonnet-5-5", "label": "Sonnet"})
m._exato_enrich_row(row, cli("sonnet", "claude-sonnet-5-5", ["low", "high", "max"]))
assert row["displayName"] == "Sonnet 5.5" and row["id"] == "claude-sonnet-5-5" and ef(row) == ["low", "high", "max"], row
row = m._claude_alias_row("x", {"model": "claude-haiku-4-5-20251001", "label": "Haiku"})
m._exato_enrich_row(row, cli("x", "claude-haiku-4-5-20251001", None, sup=False))
assert row["displayName"] == "Haiku" and row["id"] == "x" and "supportedReasoningEfforts" not in row, row
assert m._exato_version_label("claude-opus-5") == "Opus 5" and m._exato_version_label("claude-opus-5-6[1m]") == "Opus 5.6 (1M context)"
rows = [{"id": "claude-opus-5-5", "model": "claude-opus-5-5", "displayName": "Opus 5.5",
         "supportedReasoningEfforts": [{"reasoningEffort": e} for e in ("low", "medium", "high", "xhigh", "max")]}]
os.environ["OMNIGENT_CLAUDE_MODELS_FILE"] = sys.argv[2]
out = m._exato_merge_local(rows, {"claude-opus-5-5"}, frozenset())
assert [r["displayName"] for r in out] == ["Opus 5.5", "Opus 5.6", "Sonnet 5.6", "Opus 4.8", "Sonnet 5.5"]
ids = [r["id"] for r in out]
assert ids == ["claude-opus-5-5", "claude-opus-5-6", "claude-sonnet-5-6", "claude-opus-4-8", "claude-sonnet-5-5"], ids
assert ef(out[1]) == ["low", "medium", "high", "xhigh", "max"], "herda os esforcos da familia"
assert ef(out[3]) == ["low", "high"], "esforcos explicitos"
assert "supportedReasoningEfforts" not in out[2], out[2]
assert m._exato_merge_local(rows, {"claude-opus-5-5"}, frozenset({"claude-opus-5-6"}))[1]["id"] != "claude-opus-5-6", "desabilitado nao entra"
os.environ["OMNIGENT_CLAUDE_MODELS_FILE"] = sys.argv[3]
assert m._exato_merge_local(rows, set(), frozenset()) == rows, "JSON invalido e ignorado"
os.environ["OMNIGENT_CLAUDE_MODELS_FILE"] = "/nao/existe.json"
assert m._exato_merge_local(rows, set(), frozenset()) == rows and m._exato_local_signature() is None
mk = lambda *ids: [{"id": i, "model": i} for i in ids]
got = [r["id"] for r in sorted(mk("claude-opus-4-8", "opus", "claude-fable-5-2", "claude-sonnet-5-6", "claude-opus-5", "claude-haiku-5-5", "claude-opus-5-6", "claude-sonnet-5-5"), key=m._exato_version_key)]
assert got == ["claude-opus-5-6", "claude-sonnet-5-6", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-fable-5-2", "claude-opus-5", "claude-opus-4-8", "opus"], got
assert m.claude_catalog_serves_model(rows, "opus", None) and m.claude_catalog_serves_model(rows, "claude-opus-5-5", None)
PYT
"$PY" -I "$T/claude.py" "$T/a" "$T/local.json" "$T/ruim.json" 2>"$T/err"; r=$?; [ $r != 0 ] && tail -5 "$T/err"; caso $r "Claude: versao no nome, esforcos por modelo, arquivo local"

# Antigravity: familia e esforco separados, com a saida de `agy models` (US2, FR-005)
JSAG="$(ls "$T"/a/omnigent/server/static/web-ui/assets/NewChatDialog-*.js)"
cat > "$T/agy.mjs" <<'JS'
import fs from "node:fs";
const src = fs.readFileSync(process.argv[2], "utf8");
const i = src.indexOf("function omniAgyParts"), j = src.indexOf("function bf(");
const mk = new Function(src.slice(i, j) + "return {omniAgyParts,omniAgyEfforts,omniAgyPick,omniAgyCollapse,omniAgyName};");
const h = mk();
const ids = ["gemini-4-neon-low","gemini-4-neon-medium","gemini-4-neon-high","gemini-4-neon-xhigh",
  "gemini-4-carbon-low","gemini-4-carbon-medium","gemini-4-carbon-high","gemini-helium-high","gemini-helium-xhigh",
  "gemini-pro-orchestrator-neon","gemini-pro-orchestrator","claude-opus-5-5-high","claude-opus-5-5-low","gemini-5-argo-medium"];
const rows = ids.map(id => ({ id }));
const eq = (a, b, m) => { if (JSON.stringify(a) !== JSON.stringify(b)) { console.error(m, JSON.stringify(a), JSON.stringify(b)); process.exit(1); } };
eq(h.omniAgyCollapse(rows, "gemini-4-neon-xhigh").map(r => r.id),
   ["gemini-4-neon-xhigh","gemini-4-carbon-high","gemini-helium-high","gemini-pro-orchestrator-neon","gemini-pro-orchestrator","claude-opus-5-5-high","gemini-5-argo-medium"], "colapso");
eq(h.omniAgyEfforts(rows, "gemini-4-carbon-high"), ["low","medium","high"], "carbon sem xhigh");
eq(h.omniAgyEfforts(rows, "gemini-4-neon-low"), ["low","medium","high","xhigh"], "neon completo");
eq(h.omniAgyEfforts(rows, "gemini-pro-orchestrator"), [], "orchestrator sem esforco");
eq(h.omniAgyEfforts(rows, "gemini-5-argo-medium"), ["medium"], "familia nova aparece sozinha");
eq(h.omniAgyPick(rows, "gemini-4-neon-high", "xhigh"), "gemini-4-neon-xhigh", "trocar esforco");
eq(h.omniAgyPick(rows, "gemini-4-carbon-high", "xhigh"), "gemini-4-carbon-high", "esforco invalido mantem o atual");
eq(h.omniAgyPick(rows, "gemini-helium-high", "low"), "gemini-helium-high", "helium sem low no catalogo de teste");
eq(h.omniAgyName("Gemini Neon (XHigh)"), "Gemini Neon", "nome sem esforco");
JS
node "$T/agy.mjs" "$JSAG"; caso $? "Antigravity: familias, esforcos por familia e familia nova"
# Agentes (Polly, Debby): modelo e esforco antes da primeira mensagem (US6, FR-018)
cat > "$T/ag.mjs" <<'JS'
import fs from "node:fs";
const src = fs.readFileSync(process.argv[2], "utf8");
const die = m => { console.error(m); process.exit(1); };
const i = src.indexOf("function omniAgOk"), j = src.indexOf("function omniAgEnd");
if (i < 0 || j < 0) die("helpers de agente ausentes");
const od = (rows, m) => (rows.find(r => r.id === m)?.supportedReasoningEfforts ?? []).map(e => e.reasoningEffort);
const h = new Function("od", src.slice(i, j) + "return {omniAgOk,omniAgPick,omniAgLevels,omniAgModel};")(od);
const ef = (...l) => l.map(reasoningEffort => ({ reasoningEffort }));
const rows = [{ id: "a", supportedReasoningEfforts: ef("low", "high", "xhigh") }, { id: "b", supportedReasoningEfforts: ef("low", "high") }];
const eq = (a, b, m) => { if (JSON.stringify(a) !== JSON.stringify(b)) die(m + " " + JSON.stringify(a)); };
const polly = {};
eq([h.omniAgOk(polly, null, "claude-sdk"), h.omniAgOk(polly, null, "codex"), h.omniAgOk(polly, "claude-native", "claude-sdk"), h.omniAgOk(null, null, "claude-sdk")], [true, false, false, false], "quando vale");
const sel = { agentId: "p", harness: "claude-sdk", model: "a", effort: "xhigh" };
eq(h.omniAgPick(sel, "p", "claude-sdk").model, "a", "mesma escolha");
eq(h.omniAgPick(sel, "d", "claude-sdk"), { model: "", effort: "" }, "nao vaza para outro agente");
eq(h.omniAgPick(sel, "p", "codex"), { model: "", effort: "" }, "nao vaza para outro SDK");
const t2 = h.omniAgModel(rows, sel, "b"); eq([t2.model, t2.effort, t2.agentId], ["b", "", "p"], "esforco invalido sai");
eq(h.omniAgLevels(rows, "a"), ["low", "high", "xhigh"], "niveis do modelo");
eq(h.omniAgLevels(rows, ""), ["low", "medium", "high", "max"], "niveis do padrao");
for (const k of ["model_override:omniAgSend.model||P||void 0", "reasoning_effort:omniAgSend.effort||ce||void 0"]) if (!src.includes(k)) die("envio sem " + k);
if (src.includes("children:`Editar`")) die("ainda existe o link Editar na nova sessao");
JS
node "$T/ag.mjs" "$JSAG"; caso $? "agentes: modelo e esforco na nova sessao"
exit $FALHAS
