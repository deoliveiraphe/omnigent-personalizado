#!/usr/bin/env python3
"""Leva o historico da conversa para o Antigravity (agy) no Omnigent 0.26.0.

Uso:  python3 -I apply.py <site-packages/omnigent> [--revert] [--dry-run]

Cobre dois casos em que o agy comecava sem contexto:
  1. bifurcar uma sessao (ex.: Claude) escolhendo o Antigravity;
  2. trocar de host uma sessao do Antigravity (a conversa local fica no host antigo).
O historico vai como texto antes da primeira mensagem, como o Omnigent ja faz com
Cursor e Devin, e e removido da mensagem espelhada na interface.

Tambem aceita de antemao a pergunta de confianca do agy para a pasta da sessao, e
corrige a leitura das respostas do agy 1.6+, que passou a servir o RPC local
em HTTP simples (o Omnigent 0.26.0 so tentava HTTPS e a interface ficava sem resposta).

Na interface, acrescenta "Trocar de agente…" aos menus do modelo e do host; ela abre a
janela de bifurcar que o Omnigent ja tem. Aplique DEPOIS da traducao pt-BR.

Tudo ou nada: se algum trecho nao bater exatamente, nenhum arquivo e alterado.
"""
import os, shutil, subprocess, sys, tempfile

VERSION = "0.26.0"
SUFFIX = ".orig-troca-agente"

EDITS = {
"harness_plugins.py": [(
'''        _EF.GEMINI,
        _MF.GEMINI,
        _AU.OWN_AUTH,
        subagents=False,
        interrupt=True,
        streaming=True,
        fork_history=_FH.NONE,
        shell_tool_name="run_command",
''',
'''        _EF.GEMINI,
        _MF.GEMINI,
        _AU.OWN_AUTH,
        subagents=False,
        interrupt=True,
        streaming=True,
        fork_history=_FH.PREAMBLE,
        shell_tool_name="run_command",
''')],

"inner/antigravity_native_executor.py": [(
'''            try:
                await asyncio.to_thread(
                    inject_user_message_via_tui,
                    self._bridge_dir,
                    content=text,
                )
            except RuntimeError as exc:
''',
'''            # Carried-over history rides the first message only; it is cleared
            # after a successful delivery so a failed one retries with it.
            from omnigent.harnesses.devin_native.bridge import (
                clear_fork_preamble,
                read_fork_preamble,
                wrap_fork_preamble,
            )

            preamble = await asyncio.to_thread(read_fork_preamble, self._bridge_dir)
            if preamble:
                text = wrap_fork_preamble(preamble, text)
            try:
                await asyncio.to_thread(
                    inject_user_message_via_tui,
                    self._bridge_dir,
                    content=text,
                )
                if preamble:
                    await asyncio.to_thread(clear_fork_preamble, self._bridge_dir)
            except RuntimeError as exc:
''')],

"harnesses/antigravity_native/steps.py": [(
'''def _user_input_text(user_input: object) -> str:
''',
'''# History carried into the first message (see the executor's ``_deliver``). It is
# already in the Omnigent timeline, so the mirrored user turn drops it.
_CARRIED_HISTORY_RE = re.compile(
    r"\\A\\s*<omnigent_fork_history>.*?(?:</omnigent_fork_history>\\s*|\\Z)", re.DOTALL
)


def _user_input_text(user_input: object) -> str:
'''), (
'''        text = _user_input_text(step.get("userInput"))
        if not text:
            return []
        return [_user_message_event(text=text)]
''',
'''        text = _CARRIED_HISTORY_RE.sub("", _user_input_text(step.get("userInput")), count=1)
        if not text:
            return []
        return [_user_message_event(text=text)]
''')],

"harnesses/antigravity_native/rpc.py": [(
'''def _rpc_url(port: int, method: str) -> str:
''',
'''# Scheme each loopback port was seen to speak. agy up to 1.5 serves connect-RPC
# over TLS; 1.6 serves it over plain HTTP.
_RPC_SCHEMES: dict[int, str] = {}


def _rpc_scheme(port: int) -> str:
    """Return ``"http"`` when *port* answers a TLS hello with plaintext, else ``"https"``."""
    import socket
    import ssl

    if _HTTP_TRANSPORT is not None or _ASYNC_HTTP_TRANSPORT is not None:
        return "https"
    known = _RPC_SCHEMES.get(port)
    if known is not None:
        return known
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    try:
        with (
            socket.create_connection((_LOOPBACK, port), timeout=_PROBE_TIMEOUT_S) as raw,
            context.wrap_socket(raw),
        ):
            scheme = "https"
    except ssl.SSLError as exc:
        if exc.reason not in ("WRONG_VERSION_NUMBER", "HTTP_REQUEST"):
            return "https"
        scheme = "http"
    except OSError:
        return "https"  # not answering yet: do not remember a guess
    _RPC_SCHEMES[port] = scheme
    return scheme


def _rpc_url(port: int, method: str) -> str:
'''), (
'''    return f"https://{_LOOPBACK}:{port}/{_LS_SERVICE}/{method}"
''',
'''    return f"{_rpc_scheme(port)}://{_LOOPBACK}:{port}/{_LS_SERVICE}/{method}"
'''), (
'''    except httpx.HTTPError:
        return False
    return response.status_code == 200


def _conversation_matches(''',
'''    except httpx.HTTPError:
        return False
    if response.status_code != 200:
        return False
    # Plain HTTP reaches every local web service, and some answer 200 to anything:
    # require agy's own reply there. (Over TLS the handshake already filters them.)
    return url.startswith("https://") or "lastExtensionHeartbeat" in response.text


def _conversation_matches(''')],

"server/static/web-ui/assets/ForkSessionDialog-DtEC7cVE.js": [(
# Estado de cada agente no host escolhido: certo verde = instalado e conectado.
"var M=e(n(),1),N=t(),P=100;",
"var M=e(n(),1),N=t(),P=100;function OmniEstado({harness:e,host:t}){let n=t?.configured_harnesses;"
"if(!e||!n||!(e in n))return null;let r=n[e];"
"return r===!0?(0,N.jsx)(`span`,{role:`img`,\"aria-label\":`Conectado`,title:`Conectado neste host`,"
"\"data-testid\":`omni-conectado`,className:`font-semibold text-green-600 dark:text-green-400`,children:`✓`})"
":(0,N.jsx)(`span`,{className:`text-xs text-muted-foreground`,children:"
"({\"binary-missing\":`não instalado`,\"needs-auth\":`falta conectar`,\"version-too-low\":`desatualizado`,"
"\"cli-unresponsive\":`não respondeu`})[r]??`não configurado`})}"), (
"\"data-testid\":`fork-session-agent-option-same`,className:`text-sm`,children:[xn,",
"\"data-testid\":`fork-session-agent-option-same`,className:`text-sm`,children:[xn,` `,"
"(0,N.jsx)(OmniEstado,{harness:W?.harness,host:tn?.find(e=>e.host_id===F)}),"), ("Cn.map(e=>(0,N.jsx)(j,{value:e.id,\"data-testid\":`fork-session-agent-option-${e.id}`,className:`text-sm`,children:e.display_name},e.id))",
"Cn.map(e=>(0,N.jsx)(j,{value:e.id,\"data-testid\":`fork-session-agent-option-${e.id}`,className:`text-sm`,children:(0,N.jsxs)(`span`,{className:`flex items-center gap-2`,children:[e.display_name,` `,"
"(0,N.jsx)(OmniEstado,{harness:e.harness,host:tn?.find(e=>e.host_id===F)})]})},e.id))"), ("wn.map(e=>(0,N.jsx)(j,{value:e.id,\"data-testid\":`fork-session-agent-option-${e.id}`,className:`text-sm`,children:e.display_name},e.id))",
"wn.map(e=>(0,N.jsx)(j,{value:e.id,\"data-testid\":`fork-session-agent-option-${e.id}`,className:`text-sm`,children:(0,N.jsxs)(`span`,{className:`flex items-center gap-2`,children:[e.display_name,` `,"
"(0,N.jsx)(OmniEstado,{harness:e.harness,host:tn?.find(e=>e.host_id===F)})]})},e.id))")],

"server/static/web-ui/assets/useSidebarData-gC2FxD1q.js": [(
'He=[`updated`,`created`,`custom`]',
'He=[`updated`,`created`,`name`,`custom`]'), (
'function qe(e){return e.ordering===`custom`?',
'function qe(e){return e.ordering===`name`?`updated`:e.ordering===`custom`?'), (
'p=(0,V.useMemo)(()=>d.ordering===`custom`&&d.custom?',
'p=(0,V.useMemo)(()=>d.ordering===`name`?{byName:!0}:d.ordering===`custom`&&d.custom?'), (
',Le=(0,V.useMemo)(()=>x.data||b&&S.data?',
',omniTudo=(0,V.useEffect)(()=>{p?.byName&&L&&!x.isFetching&&!S.isFetching&&!x.isError&&!S.isError&&T.length+E.length<500&&Fe()},[p,L,x.isFetching,S.isFetching,x.isError,S.isError,T,E,Fe]),Le=(0,V.useMemo)(()=>x.data||b&&S.data?'), ],
"server/static/web-ui/assets/sessionsApi-D_w6Tw5q.js": [(
'function ap(e,t,n,r=`updated_at`,i){',
'var omniCmp=new Intl.Collator(`pt-BR`,{numeric:!0,sensitivity:`base`});function ap(e,t,n,r=`updated_at`,i){'), (
'c=e=>{if(!i)return 0;let t=a?.get(',
'c=e=>{if(!i||i.byName)return 0;let t=a?.get('), (
'return[...e].sort((e,t)=>{let n=o(e),r=o(t),i=c(n),a=c(r);',
'let omniN=i?.byName;return[...e].sort((e,t)=>{let n=o(e),r=o(t);if(omniN){let e=omniCmp.compare(tp(n),tp(r));if(e)return e}let i=c(n),a=c(r);'), (
'function sp(e,t,n,r){',
'function sp(e,t,n,r,omniB){'), (
'ids:[...new Set(ap(t,n,r,op(e)).map(ip))]',
'ids:[...new Set(ap(t,n,r,op(e),omniB?{byName:!0}:void 0).map(ip))]'), ],
"native/permission_modes.py": [(
'    "antigravity-native": {"default": [], "skip": ["--dangerously-skip-permissions"]},\n',
'    "antigravity-native": {\n        # agy has no --mode for its asking mode; an empty agentMode selects it.\n        "default": ["--settings", \'{"agentMode":""}\'],\n        "auto": ["--mode", "auto"],\n        "acceptEdits": ["--mode", "accept-edits"],\n        "plan": ["--mode", "plan"],\n        "skip": ["--dangerously-skip-permissions"],\n    },\n'), (
'    "antigravity-native": {"default": "manual", "skip": "full-access"},\n',
'    "antigravity-native": {\n        "default": "manual",\n        "auto": "automatic",\n        "acceptEdits": "edit-automatic",\n        "plan": "read-only",\n        "skip": "full-access",\n    },\n'), (
'def without_codex_permission_args(\n',
'def pin_antigravity_mode_args(args: Sequence[str] | None, mode: str) -> list[str]:\n    """Return agy launch *args* with exactly one mode selector, set to *mode*."""\n    kept: list[str] = []\n    rest = list(args or ())\n    while rest:\n        arg = rest.pop(0)\n        if arg == "--mode" and rest:\n            rest.pop(0)\n        elif arg == "--settings" and rest and rest[0].startswith(\'{"agentMode":\'):\n            rest.pop(0)\n        elif not arg.startswith("--mode="):\n            kept.append(arg)\n    return [*PERMISSION_LAUNCH_ARGS["antigravity-native"][mode], *kept]\n\n\ndef without_codex_permission_args(\n'), ],
"server/routes/_sessions/helpers.py": [(
'    merged_args = _merge_claude_permission_launch_args(\n        conv.terminal_launch_args,\n        mode,\n        add_if_missing=not initial_observation,\n    )\n    if conv.terminal_launch_args != merged_args:\n',
'    if conv.labels.get(_CLAUDE_NATIVE_WRAPPER_LABEL_KEY) == "antigravity-native-ui":\n        from omnigent.native.permission_modes import pin_antigravity_mode_args\n\n        merged_args = conv.terminal_launch_args\n        if "--dangerously-skip-permissions" in (merged_args or ()):\n            # The pane shows the same footer, but nothing is asked in this session.\n            mode = "bypassPermissions"\n        elif not initial_observation:\n            merged_args = pin_antigravity_mode_args(merged_args, mode)\n    else:\n        merged_args = _merge_claude_permission_launch_args(\n            conv.terminal_launch_args,\n            mode,\n            add_if_missing=not initial_observation,\n        )\n    if conv.terminal_launch_args != merged_args:\n'), ],
"server/routes/sessions/routes_core.py": [(
'                allowed_permission_modes = DEVIN_PERMISSION_MODES\n            else:\n',
'                allowed_permission_modes = DEVIN_PERMISSION_MODES\n            elif wrapper_for_permission_mode == "antigravity-native-ui":\n                if "--dangerously-skip-permissions" in (\n                    conv_for_permission_mode.terminal_launch_args or ()\n                ):\n                    raise OmnigentError(\n                        "Esta sessão foi aberta com \\"Ignorar permissões\\" e não muda de modo. "\n                        "Abra uma sessão nova para escolher outro.",\n                        code=ErrorCode.INVALID_INPUT,\n                    )\n                allowed_permission_modes = tuple(_CLAUDE_NATIVE_PERMISSION_MODES)\n            else:\n'), (
'            _merged_permission_args = _pin_claude_permission_launch_args(\n                updated.terminal_launch_args,\n                _confirmed_permission_mode,\n            )\n',
'            if updated.labels.get(_CLAUDE_NATIVE_WRAPPER_LABEL_KEY) == "antigravity-native-ui":\n                from omnigent.native.permission_modes import pin_antigravity_mode_args\n\n                _merged_permission_args = pin_antigravity_mode_args(\n                    updated.terminal_launch_args, _confirmed_permission_mode\n                )\n            else:\n                _merged_permission_args = _pin_claude_permission_launch_args(\n                    updated.terminal_launch_args,\n                    _confirmed_permission_mode,\n                )\n'), ],
"runner/app.py": [(
'            if harness in ("claude-native", "devin-native"):\n                mode = body.get("permission_mode") if isinstance(body, dict) else None\n',
'            if harness == "antigravity-native":\n                from omnigent.harnesses.antigravity_native.bridge import (\n                    ANTIGRAVITY_NATIVE_BRIDGE_ID_LABEL_KEY,\n                    bridge_dir_for_bridge_id,\n                    inject_agy_permission_mode,\n                )\n\n                _agy_labels = await _session_labels_for_runner_spawn(\n                    server_client=server_client,\n                    session_id=conversation_id,\n                )\n                _agy_bridge_id = _agy_labels.get(ANTIGRAVITY_NATIVE_BRIDGE_ID_LABEL_KEY)\n                try:\n                    _agy_mode = await asyncio.to_thread(\n                        inject_agy_permission_mode,\n                        bridge_dir_for_bridge_id(_agy_bridge_id or conversation_id),\n                        str(body.get("permission_mode")),\n                    )\n                except RuntimeError as exc:\n                    return JSONResponse(\n                        status_code=503,\n                        content={\n                            "error": "antigravity_native_permission_mode_failed",\n                            "detail": str(exc),\n                        },\n                    )\n                return JSONResponse(status_code=200, content={"permission_mode": _agy_mode})\n            if harness in ("claude-native", "devin-native"):\n                mode = body.get("permission_mode") if isinstance(body, dict) else None\n'), ],
"harnesses/antigravity_native/bridge.py": [(
'def _session_alive(socket_path: str, tmux_target: str) -> bool:\n',
'_AGY_FOOTER_MODES = {"auto": "auto", "accept-edits": "acceptEdits", "plan": "plan"}\n\n\ndef agy_permission_mode(pane: str) -> str | None:\n    """\n    Read agy\'s mode, in Claude\'s vocabulary, off the footer\'s last line.\n\n    agy names every mode there except the asking one (``"default"``).\n\n    :param pane: Captured pane text.\n    :returns: The mode, or ``None`` when the composer\'s footer isn\'t showing.\n    """\n    lines = [line for line in pane.splitlines() if line.strip()]\n    footer = lines[-1] if lines else ""\n    if "needs you" in footer or " \\u00b7 " not in footer or not (_AGY_IDLE_MARKER in footer or _AGY_ACTIVE_MARKER in footer):\n        return None\n    status = re.split(r"\\s{2,}", footer.strip())[-1]\n    return _AGY_FOOTER_MODES.get(status.split(" \\u00b7 ")[0], "default")\n\n\ndef read_agy_permission_mode(bridge_dir: Path) -> str | None:\n    """Return the mode this session\'s agy pane shows now, or ``None``."""\n    info = read_tmux_info(bridge_dir)\n    if info is None:\n        return None\n    return agy_permission_mode(_capture_pane(info["socket_path"], info["tmux_target"]))\n\n\ndef inject_agy_permission_mode(bridge_dir: Path, mode: str) -> str:\n    """\n    Switch the running agy to *mode* by cycling Shift+Tab, reading each step.\n\n    :param bridge_dir: Native Antigravity bridge directory.\n    :param mode: ``"default"``, ``"auto"``, ``"acceptEdits"`` or ``"plan"``.\n    :returns: The mode the pane settled on.\n    :raises RuntimeError: When the pane isn\'t at its composer or never shows *mode*.\n    """\n    info = _wait_for_tmux_info(bridge_dir, timeout_s=1.0)\n    socket_path, tmux_target = info["socket_path"], info["tmux_target"]\n    for _press in range(6):\n        current = agy_permission_mode(_capture_pane(socket_path, tmux_target))\n        if current == mode:\n            return mode\n        if current is None:\n            raise RuntimeError(\n                "O Antigravity está iniciando ou esperando uma resposta sua. "\n                "Responda ou aguarde e tente de novo."\n            )\n        _run_tmux(socket_path, "send-keys", "-t", tmux_target, "BTab")\n        deadline = time.monotonic() + 1.5\n        while time.monotonic() < deadline:\n            time.sleep(0.1)\n            if agy_permission_mode(_capture_pane(socket_path, tmux_target)) not in (current, None):\n                break\n    raise RuntimeError(f"O Antigravity não oferece o modo {mode!r} nesta sessão.")\n\n\ndef _session_alive(socket_path: str, tmux_target: str) -> bool:\n'), ],
"harnesses/antigravity_native/reader.py": [(
'async def run_reader_with_bridge(\n',
'@contextlib.asynccontextmanager\nasync def _report_permission_mode(\n    client: httpx.AsyncClient, current: dict[str, str], bridge_dir: Path\n):\n    """Keep the web mode picker on the mode agy\'s pane shows, Shift+Tab included."""\n    from omnigent.harnesses.antigravity_native.bridge import read_agy_permission_mode\n\n    async def _watch() -> None:\n        reported: tuple[str, str] | None = None\n        previous: str | None = None\n        while True:\n            mode = await asyncio.to_thread(read_agy_permission_mode, bridge_dir)\n            seen = (current["session_id"], mode or "")\n            # Two equal reads, so a switch still cycling is not reported midway.\n            if mode is not None and mode == previous and seen != reported:\n                first = reported is None or reported[0] != seen[0]\n                await _post_event(\n                    client,\n                    seen[0],\n                    OutboundEvent(\n                        event_type="external_permission_mode_change",\n                        data={"permission_mode": mode, "initial_observation": first},\n                        step_index=-1,\n                    ),\n                )\n                reported = seen\n            previous = mode\n            await asyncio.sleep(2.0)\n\n    task = asyncio.create_task(_watch(), name="antigravity-permission-mode")\n    try:\n        yield\n    finally:\n        task.cancel()\n        await asyncio.gather(task, return_exceptions=True)\n\n\nasync def run_reader_with_bridge(\n'), (
'        timeout=httpx.Timeout(_READER_CLIENT_TIMEOUT_SECONDS),\n    ) as client:\n\n        async def _on_pending(',
'        timeout=httpx.Timeout(_READER_CLIENT_TIMEOUT_SECONDS),\n    ) as client, _report_permission_mode(client, current, bridge_dir):\n\n        async def _on_pending('), ],
"server/static/web-ui/assets/nativeHarnessModes-BHXOsfuj.js": [(
'"antigravity-native":{default:`manual`,skip:`full-access`}',
'"antigravity-native":{default:`manual`,auto:`automatic`,acceptEdits:`edit-automatic`,plan:`read-only`,skip:`full-access`}'), (
'var s=`default`,c=`skip`,l=[{value:`default`,label:`Perguntar sempre`,description:`Pergunta antes de cada execução de ferramenta`,args:[]},',
'var s=`auto`,c=`skip`,l=[{value:`default`,label:`Manual`,description:`Pergunta antes de editar e executar comandos`,args:[`--settings`,`{"agentMode":""}`]},{value:`auto`,label:`Automático`,description:`Edições e comandos seguros são aprovados sozinhos; o resto pergunta`,args:[`--mode`,`auto`]},{value:`acceptEdits`,label:`Aceitar edições`,description:`Aplica edições de arquivos automaticamente; comandos ainda pedem confirmação`,args:[`--mode`,`accept-edits`]},{value:`plan`,label:`Plano`,description:`Apenas pesquisa e planeja; não faz edições`,args:[`--mode`,`plan`]},'), ],
"server/static/web-ui/assets/NewChatDialog-CejmfvUl.js": [(
'H?.agySkipMode??`default`',
'H?.agySkipMode??`auto`'), (
':A&&Fo!=="default"?Ji.find(',
':A?Ji.find('), ],
"server/static/web-ui/assets/WorkflowRunRow-DXw3PVS5.js": [(
'?`devin`:Bi(e)?`claude`:ge(e)?`codex`:null}',
'?`devin`:Bi(e)||Cg(e)===`antigravity-native-ui`?`claude`:ge(e)?`codex`:null}'), ],
"server/static/web-ui/assets/index-B49m9PLB.js": [(
'function AN(e){return nh(e)||Mn(e)===`devin`}',
'function AN(e){return nh(e)||Mn(e)===`devin`||e?.labels?.[`omnigent.wrapper`]===`antigravity-native-ui`}'), (
'dp.map(e=>`${oW[V.grouping]} ${e}`)',
'dp.map(e=>`${oW[V.grouping]}: ${omniQuando[e]??e}`)'), (
'`${oW[V.grouping]} ${rp(V.grouping===`created`?e.created_at:ot?.get(e.id)??(Xe?.id===e.id?Xe.updatedAt:e.updated_at),v)}`',
'`${oW[V.grouping]}: ${(e=>omniQuando[e]??e)(rp(V.grouping===`created`?e.created_at:ot?.get(e.id)??(Xe?.id===e.id?Xe.updatedAt:e.updated_at),v))}`'), (
'oW={default:`Default`,status:`Status`,harness:`Harness`,created:`Created`,updated:`Updated`},sW={updated:`Updated`,created:`Created`,custom:`Custom`},cW={harness:`Harness`,project:`Project`,updated:`Updated`,environment:`Environment`,repo:`Repo`,branch:`Branch`}',
'oW={default:`Padrão`,status:`Status`,harness:`Agente`,created:`Criação`,updated:`Atualização`},sW={updated:`Atualização`,created:`Criação`,name:`Nome (A–Z)`,custom:`Manual`},cW={harness:`Agente`,project:`Projeto`,updated:`Atualização`,environment:`Ambiente`,repo:`Repositório`,branch:`Branch`}'), (
'menuLabel:`Archived`,settingLabel:`Lista de sessões: arquivadas`',
'menuLabel:`Arquivadas`,settingLabel:`Lista de sessões: arquivadas`'), (
'let s=a===null?`Filter sessions`:`Group, sort, and filter sessions`,',
'let s=a===null?`Filtrar sessões`:`Agrupar, ordenar e filtrar sessões`,'), (
'children:e===`mine`?`Me`:`Others`},e)),_=(0,$.jsx)(u$,{label:`Proprietário`,value:e===`all`?n?`Eu e outros`:`Me`:e===`mine`?`Me`:e===`shared`?`Others`:`None`,',
'children:e===`mine`?`Eu`:`Outros`},e)),_=(0,$.jsx)(u$,{label:`Proprietário`,value:e===`all`?n?`Eu e outros`:`Eu`:e===`mine`?`Eu`:e===`shared`?`Outros`:`Nenhum`,'), (
'children:[`Archived`,(0,$.jsx)(`span`,{"aria-hidden":!0,',
'children:[`Arquivadas`,(0,$.jsx)(`span`,{"aria-hidden":!0,'), (
'(0,$.jsx)(u$,{label:`Grouping`,',
'(0,$.jsx)(u$,{label:`Agrupar por`,'), (
'(0,$.jsx)(u$,{label:`Ordering`,',
'(0,$.jsx)(u$,{label:`Ordenar por`,'), (
'(0,$.jsx)(u$,{label:`Property visibility`,',
'(0,$.jsx)(u$,{label:`Mostrar na linha`,'), (
'"aria-label":`Back from ${e}`',
'"aria-label":`Voltar de ${e}`'), (
'var d$=(0,Q.memo)(function({value:e,',
'var omniQuando={today:`hoje`,yesterday:`ontem`,"in the last 7 days":`últimos 7 dias`,"in the last 30 days":`últimos 30 dias`,earlier:`mais antigas`};function OmniOrdenar({view:e,onViewChange:t}){return(0,$.jsxs)(Wc,{children:[(0,$.jsx)(Vc,{asChild:!0,children:(0,$.jsxs)(Z,{type:`button`,variant:`ghost`,size:`xs`,"aria-label":`Ordenar sessões: ${sW[e.ordering]}`,title:`Ordenar sessões: ${sW[e.ordering]}`,"data-testid":`omni-ordenar`,className:`text-muted-foreground mobile-touch-target`,onClick:e=>e.stopPropagation(),children:[(0,$.jsx)(ti,{className:`size-3.5`}),`Ordenar`]})}),(0,$.jsx)(Gc,{align:`end`,className:`min-w-40 [&_[role=menuitemradio]]:text-ui`,children:(0,$.jsx)(Zc,{value:e.ordering,onValueChange:e=>t({ordering:e}),children:Object.entries(sW).map(([e,t])=>(0,$.jsx)(Uc,{className:`mobile-touch-target`,value:e,"data-testid":`omni-ordenar-${e}`,children:t},e))})})]})}var d$=(0,Q.memo)(function({value:e,'), (
'vr=(0,$.jsx)(d$,{value:u,onChange:d,archived:c===`archived`,onArchivedChange:f,multiUser:p,view:B?V:null,onViewChange:q})',
'vr=(0,$.jsxs)($.Fragment,{children:[B&&(0,$.jsx)(OmniOrdenar,{view:V,onViewChange:q}),(0,$.jsx)(d$,{value:u,onChange:d,archived:c===`archived`,onArchivedChange:f,multiUser:p,view:B?V:null,onViewChange:q})]})'), (
'!V.custom?Yd(ig(V),ct(),Xe,ot):void 0',
'!V.custom?Yd(ig(V),ct(),Xe,ot,V.ordering===`name`):void 0'), (
'V.custom||Yd(ig(V),n,Xe,ot),n,e,t,Xe,ot)',
'V.custom||Yd(ig(V),n,Xe,ot,V.ordering===`name`),n,e,t,Xe,ot)'), (
'L=gh(e,c&&!n,N,o),R=',
'L=gh(e,c&&!n,N,o),omniTudo=(0,Q.useEffect)(()=>{P?.byName&&c&&L.hasNextPage&&!L.isFetching&&!L.isError&&L.data.pages.length<25&&L.fetchNextPage()},[P,c,L.hasNextPage,L.isFetching,L.isError,L.data]),R='), (
# Janela de bifurcar (ja existente) aberta a partir dos menus do campo de mensagem.
"var wj=(0,Q.memo)(function({sessionId:e,",
"function OmniTrocaAgente({sessionId:e,onClose:t}){let{session:n}=M_(e);return n?(0,$.jsx)(tC,"
"{sourceSessionId:e,sourceTitle:n.title,sourceWorkspace:n.workspace,sourceHostId:n.hostId,"
"sourceGitBranch:n.gitBranch,open:!0,onOpenChange:e=>{e||t()}},`omni-troca-${e}`):null}"
"function OmniTrocaItem({sessionId:e,onOpen:t}){let{forkDisabledReason:n}=QS(e);"
"return(0,$.jsx)(hy,{\"data-testid\":`omni-trocar-agente`,disabledReason:n,onSelect:t,children:`Trocar de agente…`})}"
"var wj=(0,Q.memo)(function({sessionId:e,"), (
# Menu do modelo
"let T=Qv(),[E,D]=(0,Q.useState)(!1),[O,k]=(0,Q.useState)(!1),[A,j]=(0,Q.useState)(!1),[M,N]=(0,Q.useState)(null),P=(0,Q.useRef)(M)",
"let T=Qv(),[omniTa,omniTaSet]=(0,Q.useState)(null),[E,D]=(0,Q.useState)(!1),[O,k]=(0,Q.useState)(!1),[A,j]=(0,Q.useState)(!1),[M,N]=(0,Q.useState)(null),P=(0,Q.useRef)(M)"), (
"onBack:()=>k(!1),children:Le}):(0,$.jsx)(Eo,{",
"onBack:()=>k(!1),children:Le}):(0,$.jsxs)($.Fragment,{children:[L&&!fd(L)&&(0,$.jsx)(OmniTrocaItem,"
"{sessionId:L,onOpen:()=>omniTaSet(L)}),(0,$.jsx)(Eo,{"), (
"testId:`composer-agent-edit`,configTestId:`composer-agent-config-menu`,children:Le})});return(0,$.jsxs)($.Fragment,{children:[",
"testId:`composer-agent-edit`,configTestId:`composer-agent-config-menu`,children:Le})]})});return(0,$.jsxs)($.Fragment,{children:["
"omniTa!==null&&omniTa===L&&(0,$.jsx)(OmniTrocaAgente,{sessionId:omniTa,onClose:()=>omniTaSet(null)}),"), (
# Menu do host
"function pO({sessionId:e,onReconnect:t,starting:n=!1,appearance:r=`status`,readOnly:i=!1,launch:a}){let[o,s]=(0,Q.useState)(!1),",
"function pO({sessionId:e,onReconnect:t,starting:n=!1,appearance:r=`status`,readOnly:i=!1,launch:a}){let[omniTa,omniTaSet]=(0,Q.useState)(!1),[o,s]=(0,Q.useState)(!1),"), (
"!i&&(w||C)&&(0,$.jsx)(hy,{disabledReason:C,onSelect:()=>s(!0),",
"!i&&e&&!fd(e)&&(0,$.jsx)(OmniTrocaItem,{sessionId:e,onOpen:()=>omniTaSet(!0)}),!i&&(w||C)&&(0,$.jsx)(hy,{disabledReason:C,onSelect:()=>s(!0),"), (
"]}):j,o&&w&&(0,$.jsx)(Ti,{open:!0,onOpenChange:s,sessionId:e,currentHostId:d})]})}if(!S)return null;",
"]}):j,omniTa&&(0,$.jsx)(OmniTrocaAgente,{sessionId:e,onClose:()=>omniTaSet(!1)}),o&&w&&(0,$.jsx)(Ti,{open:!0,onOpenChange:s,sessionId:e,currentHostId:d})]})}if(!S)return null;")],

"runner/native/orchestration.py": [(
'''        raise RuntimeError(f"Invalid external_session_id for Antigravity session {session_id!r}.")
    resume = bool(external_session_id)
''',
'''        raise RuntimeError(f"Invalid external_session_id for Antigravity session {session_id!r}.")
'''), (
'''    # conversation id (the cold-start mints it below) instead of a prior run's.
    clear_bridge_state(bridge_dir)

    # agy's first-run onboarding wizard''',
'''    # conversation id (the cold-start mints it below) instead of a prior run's.
    clear_bridge_state(bridge_dir)

    # agy keeps each conversation on the host that ran it. After a host switch the
    # stored id names nothing here, so start fresh and carry the history as text.
    if external_session_id and not await asyncio.to_thread(
        _agy_conversation_is_local, bridge_dir, external_session_id
    ):
        _logger.info(
            "Antigravity conversation %s is not on this host; starting a new one with the "
            "session history (session=%s)",
            external_session_id,
            session_id,
            extra={"session_id": session_id},
        )
        external_session_id = None
    resume = bool(external_session_id)
    if not resume:
        await _stage_agy_carried_history(bridge_dir, session_id, server_client)

    # agy's first-run onboarding wizard'''), (
'''    startup_instructions = await _native_startup_instructions(
        agent_spec, server_client, session_id, workspace=workspace
    )
    try:
        await asyncio.to_thread(write_agent_instructions, bridge_dir, startup_instructions)
''',
'''    await asyncio.to_thread(_trust_agy_workspace, bridge_dir, workspace)
    startup_instructions = await _native_startup_instructions(
        agent_spec, server_client, session_id, workspace=workspace
    )
    try:
        await asyncio.to_thread(write_agent_instructions, bridge_dir, startup_instructions)
'''), (
'''async def _agy_cascade_is_locally_owned(bridge_dir: Path, cascade_id: str) -> bool:
''',
'''def _trust_agy_workspace(bridge_dir: Path, workspace: Path) -> None:
    """Pre-accept agy's folder trust prompt for the session's own workspace.

    Nobody is at the terminal to answer it, so the first web message would fail.
    Same treatment Claude, Codex and Pi get. Only this session's isolated settings
    change, never the user's; per-tool permissions are unaffected.
    """
    from omnigent.harnesses.antigravity_native.bridge import agy_gemini_dir

    path = agy_gemini_dir(bridge_dir) / "antigravity-cli" / "settings.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        trusted = data.get("trustedWorkspaces") or []
        if str(workspace) in trusted:
            return
        data["trustedWorkspaces"] = [*trusted, str(workspace)]
        tmp = path.with_name("settings.json.trust")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.chmod(0o600)
        tmp.replace(path)
    except (OSError, ValueError, TypeError, AttributeError):
        _logger.warning("Could not pre-trust the Antigravity workspace", exc_info=True)


def _agy_conversation_is_local(bridge_dir: Path, cascade_id: str) -> bool:
    """Whether this host holds agy's saved conversation *cascade_id*."""
    from omnigent.harnesses.antigravity_native.bridge import agy_conversation_db

    db = agy_conversation_db(bridge_dir, cascade_id)
    try:
        # Any extension: agy updates itself and may rename its store files.
        return any(entry.name.startswith(cascade_id) for entry in db.parent.iterdir())
    except OSError:
        return False


async def _stage_agy_carried_history(
    bridge_dir: Path, session_id: str, server_client: httpx.AsyncClient
) -> None:
    """Stage prior turns for agy's first message, if the session has any.

    Best-effort: a failure only means agy starts without the earlier context.
    """
    from omnigent.harnesses.claude_native.main import _fetch_all_session_items_for_claude_resume
    from omnigent.harnesses.devin_native.bridge import clear_fork_preamble, write_fork_preamble

    try:
        await asyncio.to_thread(clear_fork_preamble, bridge_dir)
        items = await _fetch_all_session_items_for_claude_resume(server_client, session_id)
        # An assistant turn separates real history from a new session's own prompt.
        if _devin_has_replayable_history(items):
            history = _cursor_fork_history_preamble(items)
            if len(history) > _AGY_CARRIED_HISTORY_MAX_CHARS:
                history = (
                    "[Earlier turns omitted because the conversation is long.]\\n\\n"
                    + history[-_AGY_CARRIED_HISTORY_MAX_CHARS:]
                )
            await asyncio.to_thread(write_fork_preamble, bridge_dir, history)
    except Exception:  # context carry-over is best-effort
        _logger.warning(
            "antigravity-native: could not carry prior history for %s",
            session_id,
            exc_info=True,
            extra={"session_id": session_id},
        )


#: The history is pasted into agy's terminal, so keep the newest part of a long one.
_AGY_CARRIED_HISTORY_MAX_CHARS = 200_000


async def _agy_cascade_is_locally_owned(bridge_dir: Path, cascade_id: str) -> bool:
''')],
}


def check_js(src, rel):
    if not shutil.which("node"):
        sys.exit("'node' nao encontrado (necessario para validar a interface). Nada foi alterado.")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.mjs")
        with open(path, "w", encoding="utf-8") as f:
            f.write(src)
        if subprocess.run(["node", "--check", path], capture_output=True).returncode:
            sys.exit(f"Erro de sintaxe ao alterar {rel}. Nada foi alterado.")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) != 1 or flags - {"--revert", "--dry-run"}:
        sys.exit(__doc__)
    pkg = args[0]
    dist = os.path.join(os.path.dirname(os.path.abspath(pkg)), f"omnigent-{VERSION}.dist-info")
    if not os.path.isdir(dist):
        sys.exit(f"Este patch e so para o Omnigent {VERSION}. Nada foi alterado.")

    if "--revert" in flags:
        for rel in EDITS:
            path = os.path.join(pkg, rel)
            if os.path.exists(path + SUFFIX):
                os.replace(path + SUFFIX, path)
                print("restaurado:", rel)
        return

    out, src_is_new = {}, {}
    for rel, edits in EDITS.items():
        path = os.path.join(pkg, rel)
        src = current = open(path, encoding="utf-8").read()
        if all(new in src for _, new in edits) and os.path.exists(path + SUFFIX):
            print("ja aplicado:", rel)
            continue
        # Versao anterior deste patch: refaz a partir do backup.
        if any(src.count(old) != 1 or new in src for old, new in edits) and os.path.exists(path + SUFFIX):
            src = open(path + SUFFIX, encoding="utf-8").read()
        base = src
        for old, new in edits:
            if src.count(old) != 1:
                sys.exit(f"Trecho esperado nao encontrado em {rel}. Nada foi alterado.")
            src = src.replace(old, new)
        if rel.endswith(".py"):
            compile(src, path, "exec")
        else:
            check_js(src, rel)
        out[path] = src
        src_is_new[path] = base == current
    for path, src in out.items():
        if "--dry-run" not in flags:
            if not os.path.exists(path + SUFFIX) or src_is_new[path]:
                shutil.copy2(path, path + SUFFIX)
            # Arquivo novo + rename: nao altera hardlinks do cache do uv.
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(src)
            shutil.copymode(path, tmp)
            os.replace(tmp, path)
        print("alterado:", os.path.relpath(path, pkg))


main()
