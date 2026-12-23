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
import base64, csv, hashlib, os, shutil, subprocess, sys, tempfile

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
'ids:[...new Set(ap(t,n,r,op(e),omniB?{byName:!0}:void 0).map(ip))]'), (
'displayName:`Antigravity`,iconKind:`antigravity`,sortRank:45,capabilities:[`skipPermissions`]',
'displayName:`Antigravity`,iconKind:`antigravity`,sortRank:45,capabilities:[`skipPermissions`,`modelPicker`]'), ],
"host/connect.py": [(
'        if harness == "devin-native":\n',
'        if harness == "antigravity-native":\n            try:\n                from omnigent.harnesses.antigravity_native.bridge import list_agy_cli_model_options\n\n                agy_models = await asyncio.to_thread(list_agy_cli_model_options)\n            except Exception:\n                _logger.warning("Antigravity model catalog unavailable", exc_info=True)\n                return HostModelOptionsResultFrame(\n                    request_id=frame.request_id,\n                    status="failed",\n                    error="failed to resolve Antigravity model options",\n                )\n            return HostModelOptionsResultFrame(\n                request_id=frame.request_id,\n                status="ok",\n                models=with_source(agy_models),\n            )\n\n        if harness == "devin-native":\n'), ],
"runner/model_option_routes.py": [(
'    @app.get("/v1/sessions/{session_id}/devin-model-options")\n',
'    @app.get("/v1/sessions/{session_id}/antigravity-model-options")\n    async def get_session_antigravity_model_options(session_id: str) -> JSONResponse:\n        if _session_harness_name(session_id) != "antigravity-native":\n            return JSONResponse(status_code=200, content={"models": []})\n        from omnigent.harnesses.antigravity_native.bridge import list_agy_cli_model_options\n\n        try:\n            models = await asyncio.to_thread(list_agy_cli_model_options)\n        except Exception as exc:\n            _logger.warning(\n                "Antigravity-native model discovery failed for session=%s",\n                session_id,\n                exc_info=True,\n                extra={"session_id": session_id},\n            )\n            return JSONResponse(\n                status_code=503,\n                content={\n                    "error": "antigravity_native_model_options_failed",\n                    "detail": _client_safe_error_detail(\n                        exc, context="antigravity-native model options"\n                    ),\n                },\n            )\n        return JSONResponse(\n            status_code=200,\n            content={"models": _with_model_configuration_source(session_id, models)},\n        )\n\n    @app.get("/v1/sessions/{session_id}/devin-model-options")\n'), (
'        if harness == "devin-native":\n            return await get_session_devin_model_options(session_id)\n',
'        if harness == "devin-native":\n            return await get_session_devin_model_options(session_id)\n        if harness == "antigravity-native":\n            return await get_session_antigravity_model_options(session_id)\n'), ],
"server/routes/_sessions/common.py": [(
'    _DEVIN_NATIVE_WRAPPER_LABEL_VALUE: "devin-model-options",\n',
'    _DEVIN_NATIVE_WRAPPER_LABEL_VALUE: "devin-model-options",\n    "antigravity-native-ui": "antigravity-model-options",\n'), ],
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
'                "devin-native",\n                "pi-native",\n            ):\n',
'                "devin-native",\n                "pi-native",\n                "antigravity-native",\n            ):\n'), (
'                if harness == "pi-native":\n                    return await _handle_pi_native_model_change(\n                        conversation_id,\n                        model,\n                    )\n',
'                if harness == "pi-native":\n                    return await _handle_pi_native_model_change(\n                        conversation_id,\n                        model,\n                    )\n                if harness == "antigravity-native":\n                    if model is None or not model.strip():\n                        return Response(status_code=204)\n                    from omnigent.harnesses.antigravity_native.bridge import (\n                        ANTIGRAVITY_NATIVE_BRIDGE_ID_LABEL_KEY,\n                        bridge_dir_for_bridge_id,\n                        inject_agy_model_command,\n                    )\n\n                    _agy_labels = await _session_labels_for_runner_spawn(\n                        server_client=server_client,\n                        session_id=conversation_id,\n                    )\n                    _agy_bridge_id = _agy_labels.get(ANTIGRAVITY_NATIVE_BRIDGE_ID_LABEL_KEY)\n                    try:\n                        _agy_model = await asyncio.to_thread(\n                            inject_agy_model_command,\n                            bridge_dir_for_bridge_id(_agy_bridge_id or conversation_id),\n                            model.strip(),\n                        )\n                    except (RuntimeError, ValueError) as exc:\n                        return JSONResponse(\n                            status_code=503,\n                            content={\n                                "error": "antigravity_native_model_failed",\n                                "detail": str(exc),\n                            },\n                        )\n                    try:\n                        await server_client.post(\n                            f"/v1/sessions/{conversation_id}/events",\n                            json={"type": "external_model_change", "data": {"model": _agy_model}},\n                        )\n                    except Exception:\n                        _logger.debug(\n                            "antigravity-native: failed to echo model change for %s",\n                            conversation_id,\n                            exc_info=True,\n                        )\n                    return Response(status_code=204)\n'), (
'            if harness in ("claude-native", "devin-native"):\n                mode = body.get("permission_mode") if isinstance(body, dict) else None\n',
'            if harness == "antigravity-native":\n                from omnigent.harnesses.antigravity_native.bridge import (\n                    ANTIGRAVITY_NATIVE_BRIDGE_ID_LABEL_KEY,\n                    bridge_dir_for_bridge_id,\n                    inject_agy_permission_mode,\n                )\n\n                _agy_labels = await _session_labels_for_runner_spawn(\n                    server_client=server_client,\n                    session_id=conversation_id,\n                )\n                _agy_bridge_id = _agy_labels.get(ANTIGRAVITY_NATIVE_BRIDGE_ID_LABEL_KEY)\n                try:\n                    _agy_mode = await asyncio.to_thread(\n                        inject_agy_permission_mode,\n                        bridge_dir_for_bridge_id(_agy_bridge_id or conversation_id),\n                        str(body.get("permission_mode")),\n                    )\n                except RuntimeError as exc:\n                    return JSONResponse(\n                        status_code=503,\n                        content={\n                            "error": "antigravity_native_permission_mode_failed",\n                            "detail": str(exc),\n                        },\n                    )\n                return JSONResponse(status_code=200, content={"permission_mode": _agy_mode})\n            if harness in ("claude-native", "devin-native"):\n                mode = body.get("permission_mode") if isinstance(body, dict) else None\n'), ],
"harnesses/antigravity_native/bridge.py": [(
'def _session_alive(socket_path: str, tmux_target: str) -> bool:\n',
'_AGY_FOOTER_MODES = {"auto": "auto", "accept-edits": "acceptEdits", "plan": "plan"}\n'
'_AGY_MODELS_CACHE: tuple[float, list[dict[str, object]]] = (0.0, [])\n'
'_AGY_MODELS_CACHE_TTL_S = 60.0\n\n\n'
'def parse_agy_cli_model_options(stdout: str) -> list[dict[str, object]]:\n'
'    """Parse ``agy models`` lines (``<id>\\t<displayName>``) into Omnigent picker rows."""\n'
'    options: list[dict[str, object]] = []\n'
'    seen: set[str] = set()\n'
'    for raw_line in stdout.splitlines():\n'
'        line = raw_line.strip()\n'
'        if not line:\n'
'            continue\n'
'        if "\\t" in line:\n'
'            model_id, display_name = line.split("\\t", 1)\n'
'        else:\n'
'            parts = re.split(r"\\s{2,}", line, maxsplit=1)\n'
'            if len(parts) != 2:\n'
'                continue\n'
'            model_id, display_name = parts\n'
'        model_id = model_id.strip()\n'
'        display_name = display_name.strip()\n'
'        if not model_id or " " in model_id or not display_name or model_id in seen:\n'
'            continue\n'
'        seen.add(model_id)\n'
'        options.append({"id": model_id, "displayName": display_name})\n'
'    return options\n\n\n'
'def list_agy_cli_model_options(*, timeout_s: float = 15.0) -> list[dict[str, object]]:\n'
'    """Discover Antigravity picker options from ``agy models`` with a short TTL cache."""\n'
'    global _AGY_MODELS_CACHE\n'
'    now = time.monotonic()\n'
'    expires_at, cached = _AGY_MODELS_CACHE\n'
'    if cached and now < expires_at:\n'
'        return [dict(item) for item in cached]\n'
'    from omnigent.harnesses.antigravity_native.launch import agy_binary_path\n\n'
'    completed = subprocess.run(\n'
'        [agy_binary_path(), "models"],\n'
'        check=True,\n'
'        capture_output=True,\n'
'        text=True,\n'
'        timeout=timeout_s,\n'
'    )\n'
'    options = parse_agy_cli_model_options(completed.stdout)\n'
'    if options:\n'
'        _AGY_MODELS_CACHE = (time.monotonic() + _AGY_MODELS_CACHE_TTL_S, options)\n'
'    return [dict(item) for item in options]\n\n\n'
'def agy_model_id_for_display_name(\n'
'    label: str, options: list[dict[str, object]] | None = None\n'
') -> str | None:\n'
'    """Map an agy display label (or CLI id) to the canonical ``agy --model`` id."""\n'
'    needle = label.strip().lower()\n'
'    if not needle:\n'
'        return None\n'
'    if options is None:\n'
'        try:\n'
'            options = list_agy_cli_model_options()\n'
'        except Exception:\n'
'            return None\n'
'    for opt in options:\n'
'        opt_id = str(opt.get("id") or "")\n'
'        opt_name = str(opt.get("displayName") or "")\n'
'        if needle == opt_id.lower() or needle == opt_name.lower():\n'
'            return opt_id\n'
'    return None\n\n\n'
'def agy_permission_mode(pane: str) -> str | None:\n    """\n    Read agy\'s mode, in Claude\'s vocabulary, off the footer\'s last line.\n\n    agy names every mode there except the asking one (``"default"``).\n\n    :param pane: Captured pane text.\n    :returns: The mode, or ``None`` when the composer\'s footer isn\'t showing.\n    """\n    lines = [line for line in pane.splitlines() if line.strip()]\n    footer = lines[-1] if lines else ""\n    if "needs you" in footer or " \\u00b7 " not in footer or not (_AGY_IDLE_MARKER in footer or _AGY_ACTIVE_MARKER in footer):\n        return None\n    status = re.split(r"\\s{2,}", footer.strip())[-1]\n    return _AGY_FOOTER_MODES.get(status.split(" \\u00b7 ")[0], "default")\n\n\n'
'def agy_pane_model(pane: str, options: list[dict[str, object]] | None = None) -> str | None:\n'
'    """Read the active agy model CLI id from the pane footer (and banner/history for Orchestrator)."""\n'
'    lines = [line for line in pane.splitlines() if line.strip()]\n'
'    footer = lines[-1] if lines else ""\n'
'    if "needs you" in footer or " \\u00b7 " not in footer or not (_AGY_IDLE_MARKER in footer or _AGY_ACTIVE_MARKER in footer):\n'
'        return None\n'
'    status = re.split(r"\\s{2,}", footer.strip())[-1]\n'
'    parts = [part.strip() for part in status.split(" \\u00b7 ") if part.strip()]\n'
'    if parts and parts[0] in _AGY_FOOTER_MODES:\n'
'        parts = parts[1:]\n'
'    if not parts:\n'
'        return None\n'
'    if options is None:\n'
'        try:\n'
'            options = list_agy_cli_model_options()\n'
'        except Exception:\n'
'            return None\n'
'    if parts[0].lower() == "orchestrator":\n'
'        for line in reversed(lines[:-1]):\n'
'            m = re.search(r"(?:Model set to\\s+)?(Orchestrator \\([^)]+\\))", line)\n'
'            if m:\n'
'                found = agy_model_id_for_display_name(m.group(1), options)\n'
'                if found:\n'
'                    return found\n'
'        if len(parts) >= 2:\n'
'            for opt in options:\n'
'                name = str(opt.get("displayName") or "")\n'
'                if name.lower().startswith("orchestrator (") and parts[1].lower().split()[-1] in name.lower():\n'
'                    return str(opt["id"])\n'
'        return None\n'
'    if len(parts) >= 2:\n'
'        candidate = f"{parts[0]} ({parts[1]})"\n'
'        found = agy_model_id_for_display_name(candidate, options)\n'
'        if found:\n'
'            return found\n'
'    return agy_model_id_for_display_name(parts[0], options)\n\n\n'
'def read_agy_pane_model(bridge_dir: Path) -> str | None:\n'
'    """Return the active model CLI id this session\'s agy pane shows now, or ``None``."""\n'
'    info = read_tmux_info(bridge_dir)\n'
'    if info is None:\n'
'        return None\n'
'    return agy_pane_model(_capture_pane(info["socket_path"], info["tmux_target"]))\n\n\n'
'def _wait_agy_composer_ready(socket_path: str, tmux_target: str, timeout_s: float = 12.0) -> str:\n'
'    """Wait for agy\'s composer footer after a cold wake; fail fast on pending approvals."""\n'
'    deadline = time.monotonic() + timeout_s\n'
'    while True:\n'
'        pane = _capture_pane(socket_path, tmux_target)\n'
'        if agy_permission_mode(pane) is not None:\n'
'            return pane\n'
'        lines = [line for line in pane.splitlines() if line.strip()]\n'
'        footer = lines[-1] if lines else ""\n'
'        if "needs you" in footer:\n'
'            raise RuntimeError(\n'
'                "O Antigravity está esperando uma aprovação sua. "\n'
'                "Responda primeiro e tente de novo."\n'
'            )\n'
'        if time.monotonic() >= deadline:\n'
'            raise RuntimeError(\n'
'                "O Antigravity está iniciando ou esperando uma resposta sua. "\n'
'                "Responda ou aguarde e tente de novo."\n'
'            )\n'
'        time.sleep(0.2)\n\n\n'
'def inject_agy_model_command(bridge_dir: Path, model: str) -> str:\n'
'    """Switch the running agy session to *model* via ``/model <id>`` in its TUI pane."""\n'
'    target_model = model.strip()\n'
'    if not target_model or any(ch.isspace() for ch in target_model):\n'
'        raise ValueError(f"Modelo inválido para o Antigravity: {model!r}")\n'
'    info = _wait_for_tmux_info(bridge_dir, timeout_s=4.0)\n'
'    socket_path, tmux_target = info["socket_path"], info["tmux_target"]\n'
'    before = _wait_agy_composer_ready(socket_path, tmux_target, timeout_s=12.0)\n'
'    try:\n'
'        options = list_agy_cli_model_options()\n'
'    except Exception:\n'
'        options = []\n'
'    if agy_pane_model(before, options) == target_model:\n'
'        return target_model\n'
'    expected_display = next(\n'
'        (str(o["displayName"]) for o in options if o.get("id") == target_model), None\n'
'    )\n'
'    before_set = before.count("Model set to ")\n'
'    before_invalid = before.count("Invalid model ")\n'
'    _run_tmux(socket_path, "send-keys", "-t", tmux_target, "C-u")\n'
'    time.sleep(0.05)\n'
'    _run_tmux(socket_path, "send-keys", "-t", tmux_target, "-l", f"/model {target_model}")\n'
'    time.sleep(0.15)\n'
'    _run_tmux(socket_path, "send-keys", "-t", tmux_target, "Enter")\n'
'    deadline = time.monotonic() + 5.0\n'
'    while time.monotonic() < deadline:\n'
'        time.sleep(0.15)\n'
'        pane = _capture_pane(socket_path, tmux_target)\n'
'        if pane.count("Invalid model ") > before_invalid:\n'
'            raise RuntimeError(f"Modelo não disponível no Antigravity: {target_model}")\n'
'        if pane.count("Model set to ") > before_set:\n'
'            if expected_display is None or f"Model set to {expected_display}" in pane:\n'
'                return target_model\n'
'        if options and agy_pane_model(pane, options) == target_model:\n'
'            return target_model\n'
'    raise RuntimeError(\n'
'        f"O Antigravity não confirmou a troca para o modelo {target_model!r}. Tente novamente."\n'
'    )\n\n\n'
'def read_agy_permission_mode(bridge_dir: Path) -> str | None:\n    """Return the mode this session\'s agy pane shows now, or ``None``."""\n    info = read_tmux_info(bridge_dir)\n    if info is None:\n        return None\n    return agy_permission_mode(_capture_pane(info["socket_path"], info["tmux_target"]))\n\n\ndef inject_agy_permission_mode(bridge_dir: Path, mode: str) -> str:\n    """\n    Switch the running agy to *mode* by cycling Shift+Tab, reading each step.\n\n    :param bridge_dir: Native Antigravity bridge directory.\n    :param mode: ``"default"``, ``"auto"``, ``"acceptEdits"`` or ``"plan"``.\n    :returns: The mode the pane settled on.\n    :raises RuntimeError: When the pane isn\'t at its composer or never shows *mode*.\n    """\n    info = _wait_for_tmux_info(bridge_dir, timeout_s=4.0)\n    socket_path, tmux_target = info["socket_path"], info["tmux_target"]\n    _wait_agy_composer_ready(socket_path, tmux_target, timeout_s=12.0)\n    for _press in range(6):\n        current = agy_permission_mode(_capture_pane(socket_path, tmux_target))\n        if current == mode:\n            return mode\n        if current is None:\n            raise RuntimeError(\n                "O Antigravity está iniciando ou esperando uma resposta sua. "\n                "Responda ou aguarde e tente de novo."\n            )\n        _run_tmux(socket_path, "send-keys", "-t", tmux_target, "BTab")\n        deadline = time.monotonic() + 1.5\n        while time.monotonic() < deadline:\n            time.sleep(0.1)\n            if agy_permission_mode(_capture_pane(socket_path, tmux_target)) not in (current, None):\n                break\n    raise RuntimeError(f"O Antigravity não oferece o modo {mode!r} nesta sessão.")\n\n\ndef _session_alive(socket_path: str, tmux_target: str) -> bool:\n'), ],
"harnesses/antigravity_native/reader.py": [(
'    display_name = _resolve_display_name(model_enum, catalog)\n    step_idx = _step_index(step) or 0\n    await _post_event(\n        client,\n        session_id,\n        OutboundEvent(\n            event_type=_EXTERNAL_MODEL_CHANGE,\n            data={"model": display_name},\n            step_index=step_idx,\n        ),\n    )\n',
'    display_name = _resolve_display_name(model_enum, catalog)\n    from omnigent.harnesses.antigravity_native.bridge import agy_model_id_for_display_name\n\n    reported_model = await asyncio.to_thread(agy_model_id_for_display_name, display_name) or display_name\n    step_idx = _step_index(step) or 0\n    await _post_event(\n        client,\n        session_id,\n        OutboundEvent(\n            event_type=_EXTERNAL_MODEL_CHANGE,\n            data={"model": reported_model},\n            step_index=step_idx,\n        ),\n    )\n'), (
'async def run_reader_with_bridge(\n',
'@contextlib.asynccontextmanager\nasync def _report_permission_mode(\n    client: httpx.AsyncClient, current: dict[str, str], bridge_dir: Path\n):\n    """Keep the web mode and model pickers on what agy\'s pane shows."""\n    from omnigent.harnesses.antigravity_native.bridge import (\n        read_agy_pane_model,\n        read_agy_permission_mode,\n    )\n\n    async def _watch() -> None:\n        reported: tuple[str, str] | None = None\n        previous: str | None = None\n        reported_model: tuple[str, str] | None = None\n        previous_model: str | None = None\n        while True:\n            mode = await asyncio.to_thread(read_agy_permission_mode, bridge_dir)\n            seen = (current["session_id"], mode or "")\n            # Two equal reads, so a switch still cycling is not reported midway.\n            if mode is not None and mode == previous and seen != reported:\n                first = reported is None or reported[0] != seen[0]\n                await _post_event(\n                    client,\n                    seen[0],\n                    OutboundEvent(\n                        event_type="external_permission_mode_change",\n                        data={"permission_mode": mode, "initial_observation": first},\n                        step_index=-1,\n                    ),\n                )\n                reported = seen\n            previous = mode\n            model = await asyncio.to_thread(read_agy_pane_model, bridge_dir)\n            seen_model = (current["session_id"], model or "")\n            if model is not None and model == previous_model and seen_model != reported_model:\n                await _post_event(\n                    client,\n                    seen_model[0],\n                    OutboundEvent(\n                        event_type=_EXTERNAL_MODEL_CHANGE,\n                        data={"model": model},\n                        step_index=-1,\n                    ),\n                )\n                reported_model = seen_model\n            previous_model = model\n            await asyncio.sleep(2.0)\n\n    task = asyncio.create_task(_watch(), name="antigravity-permission-mode")\n    try:\n        yield\n    finally:\n        task.cancel()\n        await asyncio.gather(task, return_exceptions=True)\n\n\nasync def run_reader_with_bridge(\n'), (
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
':A?Ji.find('), (
'{data:Hc,isLoading:Uc,error:Wc}=da(G,`devin-native`,Dc(`devin-native`),{poll:Q===`devin-native`}),',
'{data:Hc,isLoading:Uc,error:Wc}=da(G,`devin-native`,Dc(`devin-native`),{poll:Q===`devin-native`}),{data:omniAgyRaw,isLoading:omniAgyLoad,error:omniAgyErr}=da(G,`antigravity-native`,Dc(`antigravity-native`),{poll:Q===`antigravity-native`}),'), (
'hl=(0,J.useMemo)(()=>K?rl??[]:(Vc??[]).map(e=>({id:e.id,model:e.model,displayName:xd(e),isDefault:e.isDefault,source:e.source})),[Vc,K,rl]),',
'hl=(0,J.useMemo)(()=>K?rl??[]:(Vc??[]).map(e=>({id:e.id,model:e.model,displayName:xd(e),isDefault:e.isDefault,source:e.source})),[Vc,K,rl]),omniAgy=(0,J.useMemo)(()=>K?rl??[]:(omniAgyRaw??[]).map(e=>({id:e.id,model:e.model,displayName:xd(e),isDefault:e.isDefault,source:e.source})),[omniAgyRaw,K,rl]),'), (
'if(Sl&&!gl){let t=hl.find(e=>e.id===Ho)?.displayName??Cd(hl),n=Dd(Wo);return[{label:`Model`,value:t},...Q===`pi-native`&&n?[{label:`Thinking level`,value:n}]:[],...e(hl)]}',
'if(Sl&&!gl){let r=Q===`antigravity-native`?omniAgy:hl,t=r.find(e=>e.id===Ho)?.displayName??Cd(r),n=Dd(Wo);return[{label:`Model`,value:t},...Q===`pi-native`&&n?[{label:`Thinking level`,value:n}]:[],...xl?[{label:`Permission mode`,value:Ji.find(e=>e.value===Fo)?.label??Fo}]:[],...e(r)]}'), (
'[sl,rl,qc.data?.provider_label,Tl,bo,xo,gl,vl,yl,xl,bl,Lo,Sl,Z,Zr,Al,Ho,fl,pl,hl,Wo,Co,To,Do,No,Fo,Bo,Q]),',
'[sl,rl,qc.data?.provider_label,Tl,bo,xo,gl,vl,yl,xl,bl,Lo,Sl,Z,Zr,Al,Ho,fl,pl,hl,omniAgy,Wo,Co,To,Do,No,Fo,Bo,Q]),'), (
'Fl=sl?rl??[]:gl?fl:Q===`devin-native`?ml:Q===`pi-native`?hl:Q===`codex-native`?pl:[],Il=$c||!K&&G!==null&&(Q===`claude-native`?kc:Q===`codex-native`?Mc:Q===`pi-native`?Fc:Q===`devin-native`&&Uc),Ll=K?ll||nl?Error(ll??nl):null:Q===`claude-native`?Ac:Q===`codex-native`?Nc:Q===`devin-native`?Wc:null,',
'Fl=sl?rl??[]:gl?fl:Q===`devin-native`?ml:Q===`pi-native`?hl:Q===`antigravity-native`?omniAgy:Q===`codex-native`?pl:[],Il=$c||!K&&G!==null&&(Q===`claude-native`?kc:Q===`codex-native`?Mc:Q===`pi-native`?Fc:Q===`antigravity-native`?omniAgyLoad:Q===`devin-native`&&Uc),Ll=K?ll||nl?Error(ll??nl):null:Q===`claude-native`?Ac:Q===`codex-native`?Nc:Q===`antigravity-native`?omniAgyErr:Q===`devin-native`?Wc:null,'), (
'Du={"claude-native":zc,"codex-native":Bc,"pi-native":Vc,"devin-native":Hc},',
'Du={"claude-native":zc,"codex-native":Bc,"pi-native":Vc,"devin-native":Hc,"antigravity-native":omniAgyRaw},'), (
't.iconKind===`pi`?hl:t.iconKind===`devin`?ml:[]',
't.iconKind===`pi`?hl:t.iconKind===`antigravity`?omniAgy:t.iconKind===`devin`?ml:[]'), (
'Uu=Q===`pi-native`?hl:Q===`claude-native`?fl:Q===`devin-native`?ml:Q===`codex-native`?pl:[],',
'Uu=Q===`pi-native`?hl:Q===`antigravity-native`?omniAgy:Q===`claude-native`?fl:Q===`devin-native`?ml:Q===`codex-native`?pl:[],'), (
'else yl?Po(n(Wi,Ui)):xl?Io(n(Ji,Qi)):bl&&Ro(n(qi,Xi))},[Qc,Q,fl,pl,hl,Hu,Yu,Le])',
'else yl?Po(n(Wi,Ui)):xl?(Io(n(Ji,Qi)),Xo(i(omniAgy)??(t.model!=null&&omniAgy.some(e=>e.id===t.model)?t.model:``))):bl&&Ro(n(qi,Xi))},[Qc,Q,fl,pl,hl,omniAgy,Hu,Yu,Le])'), ],
"server/static/web-ui/assets/WorkflowRunRow-DXw3PVS5.js": [(
'function xg(e,t,n,r){if(e===`claude`||e===`codex`){',
'function xg(e,t,n,r){if(e===`claude`||e===`codex`||e===`antigravity`){'), (
'case`pi-native-ui`:return`pi`;default:',
'case`pi-native-ui`:return`pi`;case`antigravity-native-ui`:return`antigravity`;default:'), (
'?`devin`:Bi(e)?`claude`:ge(e)?`codex`:null}',
'?`devin`:Bi(e)||Cg(e)===`antigravity-native-ui`?`claude`:ge(e)?`codex`:null}'), ],
"server/static/web-ui/assets/index-B49m9PLB.js": [(
'if(e===`devin`)return`Devin`;',
'if(e===`devin`)return`Devin`;if(e===`antigravity`)return`Antigravity`;'), (
'var bj={codex:`codex-native`,claude:`claude-native`,devin:`devin-native`};',
'var bj={codex:`codex-native`,claude:`claude-native`,devin:`devin-native`,antigravity:`antigravity-native`};'), (
'f=t===`claude`||t===`codex`||t===`cursor`||t===`kiro`||t===`pi`||t===`opencode`||t===`devin`||t===`acp`||t===`configured`,',
'f=t===`claude`||t===`codex`||t===`cursor`||t===`kiro`||t===`pi`||t===`opencode`||t===`devin`||t===`antigravity`||t===`acp`||t===`configured`,'), (
'_=l?c??u:d?t===`cursor`||t===`kiro`?c:t===`opencode`||t===`pi`||t===`devin`?c??u:null:h?u:c??u,',
'_=l?c??u:d?t===`cursor`||t===`kiro`?c:t===`opencode`||t===`pi`||t===`devin`?c??u:t===`antigravity`?u??c:null:h?u:t===`antigravity`?u??c:c??u,'), (
'Oe=De===`claude`?`claude-native`:De===`codex`?`codex-native`:De===`pi`?`pi-native`:null,',
'Oe=De===`claude`?`claude-native`:De===`codex`?`codex-native`:De===`pi`?`pi-native`:De===`antigravity`?`antigravity-native`:null,'), (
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
"harnesses/claude_native/main.py": [(
r'''    return {"id": alias, "model": model, "displayName": label or alias}
''',
r'''    return {"id": alias, "model": model, "displayName": label or alias}


_EXATO_MODEL_RE = re.compile(r"^claude-(opus|sonnet|haiku|fable)-(\d+)(?:-(\d{1,2}))?(\[1m\])?$")
_EXATO_ALIASES = ("opus", "sonnet", "haiku", "fable")


def _exato_version_label(model_id: object) -> str | None:
    """Exact-version label for a canonical id (``claude-sonnet-5-5`` -> ``Sonnet 5.5``)."""
    match = _EXATO_MODEL_RE.match(model_id) if isinstance(model_id, str) else None
    if match is None:
        return None
    family, major, minor, one_m = match.groups()
    label = f"{family.capitalize()} {major}.{minor}" if minor else f"{family.capitalize()} {major}"
    return f"{label} (1M context)" if one_m else label


def _exato_efforts(levels: object) -> list[dict[str, str]] | None:
    """Rows' ``supportedReasoningEfforts`` from the CLI's own effort levels."""
    if not isinstance(levels, list):
        return None
    names = [level for level in levels if isinstance(level, str) and level]
    return [{"reasoningEffort": name} for name in names] or None


def _exato_enrich_row(row: dict[str, object], cli_model: Mapping[str, object]) -> None:
    """Name the row by its exact version, launch it by the exact id, attach its efforts."""
    exact = _exato_version_label(row.get("model"))
    if exact is not None:
        row["displayName"] = exact
        row["id"] = row["model"]
    if cli_model.get("supportsEffort") is not False:
        efforts = _exato_efforts(cli_model.get("supportedEffortLevels"))
        if efforts is not None:
            row["supportedReasoningEfforts"] = efforts


def _exato_local_path() -> Path:
    override = os.environ.get("OMNIGENT_CLAUDE_MODELS_FILE")
    if override:
        return Path(override)
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "omnigent-personalizado" / "claude-models.json"


def _exato_local_signature() -> tuple[int, int] | None:
    """Changes whenever the local catalog file does, so the cached catalog is re-probed."""
    try:
        stat = _exato_local_path().stat()
    except OSError:
        return None
    return (stat.st_mtime_ns, stat.st_size)


def _exato_local_models() -> list[dict[str, Any]]:
    path = _exato_local_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        _logger.warning("Ignoring unreadable Claude models file %s", path, exc_info=True)
        return []
    items = data.get("models") if isinstance(data, dict) else None
    return [
        item
        for item in (items if isinstance(items, list) else [])
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"].strip()
    ]


def _exato_version_key(row: Mapping[str, object]) -> tuple[int, int, int, int, int]:
    """Newest version first; same version by family; rows without a version last."""
    match = _EXATO_MODEL_RE.match(str(row.get("model") or ""))
    if match is None:
        return (1, 0, 0, 0, 0)
    family, major, minor, one_m = match.groups()
    return (0, -int(major), -int(minor or 0), _EXATO_ALIASES.index(family), 1 if one_m else 0)


def _exato_merge_local(
    rows: list[dict[str, object]],
    seen_models: set[object],
    disabled_models: frozenset[str],
) -> list[dict[str, object]]:
    """Add the versions listed in the local file that the CLI catalog does not return."""
    merged = list(rows)
    for item in _exato_local_models():
        model_id = item["id"].strip()
        if model_id in seen_models or model_id in disabled_models:
            continue
        if any(row.get("id") == model_id or row.get("model") == model_id for row in merged):
            continue
        label = item.get("displayName")
        row: dict[str, object] = {
            "id": model_id,
            "model": model_id,
            "displayName": label
            if isinstance(label, str) and label.strip()
            else _exato_version_label(model_id) or model_id,
        }
        efforts = _exato_efforts(item.get("efforts"))
        if efforts is None:
            match = _EXATO_MODEL_RE.match(model_id)
            for other in merged:
                other_match = _EXATO_MODEL_RE.match(str(other.get("model") or ""))
                if match and other_match and other_match.group(1) == match.group(1):
                    efforts = cast("list[dict[str, str]] | None", other.get("supportedReasoningEfforts"))
                    if efforts:
                        break
        if efforts:
            row["supportedReasoningEfforts"] = efforts
        merged.append(row)
        seen_models.add(model_id)
    return merged
'''), (
r'''        row = _claude_alias_row(alias, resolution)
''',
r'''        row = _claude_alias_row(alias, resolution)
        _exato_enrich_row(row, model)
'''), (
r'''    return ClaudeModelProbe(
        alias_rows=alias_rows,''',
r'''    alias_rows = sorted(
        _exato_merge_local(alias_rows, seen_models, disabled_models), key=_exato_version_key
    )
    return ClaudeModelProbe(
        alias_rows=alias_rows,'''), (
r'''        "control-picker-v3",
''',
r'''        "control-picker-v3-exato-ordenado",
        _exato_local_signature(),
'''), (
r'''    if catalog_contains(rows, model):
        return True
    if claude_config is None and _ambient_env_is_non_anthropic_gateway():
''',
r'''    if catalog_contains(rows, model):
        return True
    bare = model.lower().split("[", 1)[0]
    if bare in _EXATO_ALIASES and any(f"claude-{bare}-" in str(row.get("model") or "") for row in rows):
        return True
    if claude_config is None and _ambient_env_is_non_anthropic_gateway():
''')],
}

# Seletor exato (spec 005): esforço por modelo no Claude e família/esforço separados no Antigravity.
_ND = "server/static/web-ui/assets/NewChatDialog-CejmfvUl.js"
EDITS[_ND].append((
r"""function bf(e,t,n){return e===`claude-native`?vf:""",
r"""function omniAgyParts(e){let t=/^(.*)-(low|medium|high|xhigh)$/.exec(e||``);return t?{base:t[1],effort:t[2]}:{base:e||``,effort:null}}function omniAgyEfforts(e,t){let n=omniAgyParts(t).base;return[`low`,`medium`,`high`,`xhigh`].filter(t=>e.some(e=>omniAgyParts(e.id).base===n&&omniAgyParts(e.id).effort===t))}function omniAgyPick(e,t,n){let r=omniAgyParts(t).base;return e.find(e=>omniAgyParts(e.id).base===r&&omniAgyParts(e.id).effort===n)?.id??t}function omniAgyCollapse(e,t){let n=omniAgyParts(t).base,r=new Map;for(let i of e){let e=omniAgyParts(i.id),a=r.get(e.base);(a===void 0||(e.base===n?i.id===t:e.effort===`high`&&omniAgyParts(a.id).effort!==`high`))&&r.set(e.base,i)}return[...r.values()]}function omniAgyName(e){return e.replace(/ \((?:Low|Medium|High|XHigh)\)$/,``)}function bf(e,t,n){return e===`antigravity-native`?omniAgyEfforts(t,n).map(e=>({value:e,label:Dd(e)})):e===`claude-native`?(od(t,n||t.find(e=>e.isDefault)?.id).length?od(t,n||t.find(e=>e.isDefault)?.id).map(e=>({value:e,label:Dd(e)})):vf):"""))
EDITS[_ND].append((
r"""...Fl.map(e=>({key:e.id,label:by(xd(e)),checked:""",
r"""...(Q===`antigravity-native`?omniAgyCollapse(Fl,Ho):Fl).map(e=>({key:e.id,label:Q===`antigravity-native`?omniAgyName(by(xd(e))):by(xd(e)),checked:"""))
EDITS[_ND].append((
r"""onSelect:e.fusion?()=>yu(e.fusion.default):()=>au(e.isDefault?hf:e.id),testId:`new-chat-landing-agent-model-${e.id}`""",
r"""onSelect:e.fusion?()=>yu(e.fusion.default):()=>au(e.isDefault?hf:Q===`antigravity-native`?omniAgyPick(Fl,e.id,omniAgyParts(Ho).effort):e.id),testId:`new-chat-landing-agent-model-${e.id}`"""))
EDITS[_ND].append((
r"""choices:[{key:`__default__`,label:`Padrão`,checked:!Al&&Wo===``,disabled:Al,onSelect:()=>ou(gf),testId:`new-chat-landing-agent-effort-default`},...nu.map(e=>({key:e.value,label:e.label,checked:!Al&&Wo===e.value,disabled:Al,onSelect:()=>ou(e.value),""",
r"""choices:[...Q===`antigravity-native`?[]:[{key:`__default__`,label:`Padrão`,checked:!Al&&Wo===``,disabled:Al,onSelect:()=>ou(gf),testId:`new-chat-landing-agent-effort-default`}],...nu.map(e=>({key:e.value,label:e.label,checked:!Al&&(Q===`antigravity-native`?omniAgyParts(Ho).effort===e.value:Wo===e.value),disabled:Al,onSelect:()=>Q===`antigravity-native`?au(omniAgyPick(Fl,Ho,e.value)):ou(e.value),"""))
_WR = "server/static/web-ui/assets/WorkflowRunRow-DXw3PVS5.js"
_IX = "server/static/web-ui/assets/index-B49m9PLB.js"
_OMNI_AGY_HELPERS = r"""function omniAgyParts(e){let t=/^(.*)-(low|medium|high|xhigh)$/.exec(e||``);return t?{base:t[1],effort:t[2]}:{base:e||``,effort:null}}function omniAgyEfforts(e,t){let n=omniAgyParts(t).base;return[`low`,`medium`,`high`,`xhigh`].filter(t=>e.some(e=>omniAgyParts(e.id).base===n&&omniAgyParts(e.id).effort===t))}function omniAgyPick(e,t,n){let r=omniAgyParts(t).base;return e.find(e=>omniAgyParts(e.id).base===r&&omniAgyParts(e.id).effort===n)?.id??t}function omniAgyCollapse(e,t){let n=omniAgyParts(t).base,r=new Map;for(let i of e){let e=omniAgyParts(i.id),a=r.get(e.base);(a===void 0||(e.base===n?i.id===t:e.effort===`high`&&omniAgyParts(a.id).effort!==`high`))&&r.set(e.base,i)}return[...r.values()]}function omniAgyName(e){return e.replace(/ \((?:Low|Medium|High|XHigh)\)$/,``)}"""
EDITS[_WR].append((
r"""function Tg(e,t=[],n=null,r=null){switch(Cg(e)){case`claude-code-native-ui`:return vg;""",
_OMNI_AGY_HELPERS + r"""function Tg(e,t=[],n=null,r=null){switch(Cg(e)){case`claude-code-native-ui`:return t.length&&gt(t,n).length?gt(t,n):vg;case`antigravity-native-ui`:return omniAgyEfforts(t,n);"""))
EDITS[_WR].append((
r"""function Dg(e,t=null){return ve(e,t)}""",
r"""function Dg(e,t=null){return Cg(e)===`antigravity-native-ui`||ve(e,t)}"""))
EDITS[_IX].append((
r"""var bj={codex:`codex-native`""",
_OMNI_AGY_HELPERS + r"""var bj={codex:`codex-native`"""))
EDITS[_IX].append((
r"""...re.map(e=>({key:e.id,label:bo(e),checked:!W&&(""",
r"""...(u===`antigravity`?omniAgyCollapse(re,ie):re).map(e=>({key:e.id,label:u===`antigravity`?omniAgyName(bo(e)):bo(e),checked:!W&&("""))
EDITS[_IX].append((
r"""onSelect:()=>he(be(e.id)),testId:`composer-agent-model-${e.id}`""",
r"""onSelect:()=>he(be(u===`antigravity`?omniAgyPick(re,e.id,omniAgyParts(ie).effort):e.id)),testId:`composer-agent-model-${e.id}`"""))
EDITS[_IX].append((
r"""Ce=c&&fe.length>0?Se(fe,U,W,ge):void 0""",
r"""Ce=c&&fe.length>0?Se(fe,u===`antigravity`?omniAgyParts(ie).effort:U,W,u===`antigravity`?e=>he(be(omniAgyPick(re,ie,e))):ge):void 0"""))

# Modelo e esforco na nova sessao tambem para agentes (Polly, Debby): so o Claude SDK tem catalogo.
EDITS[_ND].append((
r"""function Dd(e){""",
r"""function omniAgOk(e,t,n){return!!e&&!t&&n===`claude-sdk`}function omniAgPick(e,t,n){return e&&e.agentId===t&&e.harness===n?e:{model:``,effort:``}}function omniAgLevels(e,t){return t?od(e,t):[`low`,`medium`,`high`,`max`]}function omniAgModel(e,t,n){return{...t,model:n,effort:omniAgLevels(e,n).includes(t.effort)?t.effort:``}}function omniAgEnd(){}function Dd(e){"""))
EDITS[_ND].append((
r"""Gc=Q??Bo??Z?.harness??null,""",
r"""Gc=Q??Bo??Z?.harness??null,omniAgOn=omniAgOk(Z,Q,Gc),{data:omniAgRows,isLoading:omniAgBusy}=da(G,`claude-sdk`,omniAgOn&&Oi&&vc?.status===`online`,{poll:omniAgOn}),[omniAgSel,omniAgSetSel]=(0,J.useState)(null),omniAgCur=omniAgPick(omniAgSel,X,Gc),"""))
# envio
EDITS[_ND].append((
r"""model_override:P??void 0,reasoning_effort:ce??void 0,""",
r"""model_override:omniAgSend.model||P||void 0,reasoning_effort:omniAgSend.effort||ce||void 0,"""))
EDITS[_ND].append((
r""",F=Fl.find(e=>e.isDefault),le=F?.model??F?.id??null,""",
r""",omniAgSend=omniAgOn&&!sl&&!Tl&&!M?omniAgCur:{model:``,effort:``},F=Fl.find(e=>e.isDefault),le=F?.model??F?.id??null,"""))
# menu "editar" do agente
EDITS[_ND].append((
r"""models:xu,efforts:Su,extra:Cu})""",
r"""models:!sl&&omniAgOn?{testId:`new-chat-landing-agent-models`,header:`Models`,leading:(omniAgRows??[]).length?null:(0,Y.jsx)(`div`,{className:`whitespace-normal px-2 py-1 text-xs text-muted-foreground`,children:omniAgBusy?`Carregando modelos…`:`Modelos indisponíveis; a sessão usa o modelo padrão.`}),choices:[{key:`__default__`,label:`Padrão`,checked:!omniAgCur.model,onSelect:()=>omniAgSetSel({agentId:X,harness:Gc,model:``,effort:omniAgLevels([],``).includes(omniAgCur.effort)?omniAgCur.effort:``}),testId:`new-chat-landing-agent-model-default`},...(omniAgRows??[]).map(e=>({key:e.id,label:xd(e),checked:omniAgCur.model===e.id,onSelect:()=>omniAgSetSel(omniAgModel(omniAgRows,{...omniAgCur,agentId:X,harness:Gc},e.id)),testId:`new-chat-landing-agent-model-${e.id}`,className:`whitespace-normal break-words [&>span:last-child]:min-w-0`,modelOption:e}))]}:!sl&&El&&!Q&&Gc!==`auto`&&!xu?{testId:`new-chat-landing-agent-models`,header:`Models`,leading:(0,Y.jsx)(`div`,{className:`max-w-56 whitespace-normal px-2 py-1 text-xs text-muted-foreground`,children:`Este SDK não informa a lista de modelos; a sessão usa o modelo padrão.`}),choices:[]}:xu,efforts:!sl&&omniAgOn?{testId:`new-chat-landing-agent-efforts`,header:`Effort`,choices:[``,...omniAgLevels(omniAgRows??[],omniAgCur.model)].map(e=>({key:e||`__default__`,label:e?Dd(e):`Padrão`,checked:omniAgCur.effort===e,onSelect:()=>omniAgSetSel({...omniAgCur,agentId:X,harness:Gc,effort:e}),testId:`new-chat-landing-agent-effort-${e||`default`}`}))}:Su,extra:Cu})"""))
# trocar o SDK descarta a escolha
EDITS[_ND].append((
r"""su=(0,J.useCallback)((e,t)=>{gd(null),""",
r"""su=(0,J.useCallback)((e,t)=>{omniAgSetSel(null),gd(null),"""))
# o valor escolhido aparece no botao do agente
EDITS[_ND].append((
r"""Nl=Ml.filter(e=>e.label===`SDK`||e.label===`Model`||e.label===`Effort`||e.label===`Thinking level`)""",
r"""Nl=[...Ml.filter(e=>e.label===`SDK`||e.label===`Model`||e.label===`Effort`||e.label===`Thinking level`),...omniAgOn&&!sl&&omniAgCur.model?[{label:`Modelo`,value:xd((omniAgRows??[]).find(e=>e.id===omniAgCur.model)??{id:omniAgCur.model})}]:[],...omniAgOn&&!sl&&omniAgCur.effort?[{label:`Effort`,value:Dd(omniAgCur.effort)}]:[]]"""))
EDITS[_ND].append((
r"""[&>svg]:hidden`,p,o&&`opacity-100`),children:`Editar`""",
r"""[&>svg]:hidden`,p,o&&`opacity-100`),children:`Modelo e esforço`"""))

# Linha do harness/agente na nova sessao: acesso sempre visivel (FR-019).
EDITS[_ND].append((
r"""hover:text-foreground hover:underline`,m.active||y||a?`opacity-100`:k(`opacity-0`,h?`group-hover/agent:opacity-100`:`group-focus-within/agent:opacity-100`)),children:`Editar`""",
r"""hover:text-foreground underline`,`opacity-100`),children:`Modelo e esforço`"""))

EDITS[_ND].append((
r"""je=_e?wd(_e.value):Oe,""",
r"""je=_e?[wd(_e.value),D.find(e=>e.label===`Modelo`)?.value,Oe].filter(Boolean).join(` · `):Oe,"""))

# O patch altera a interface sem mudar o nome dos arquivos: o navegador precisa revalidar (ETag),
# senao fica um ano com o JavaScript antigo.
EDITS["server/app.py"] = [(
'''_WEB_UI_ASSET_CACHE_CONTROL = "public, max-age=31536000, immutable"''',
'''_WEB_UI_ASSET_CACHE_CONTROL = "no-cache"''')]


def check_js(src, rel):
    if not shutil.which("node"):
        sys.exit("'node' nao encontrado (necessario para validar a interface). Nada foi alterado.")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "x.mjs")
        with open(path, "w", encoding="utf-8") as f:
            f.write(src)
        if subprocess.run(["node", "--check", path], capture_output=True).returncode:
            sys.exit(f"Erro de sintaxe ao alterar {rel}. Nada foi alterado.")


# Hash do ultimo resultado gravado: reconhece na interface um arquivo ja alterado por outra versao.
HASH = ".sha-troca-agente"


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def read_or_none(path):
    return read(path) if os.path.exists(path) else None


def write(path, text, mode_from):
    # Arquivo novo + rename: nao altera hardlinks do cache do uv.
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    shutil.copymode(mode_from, tmp)
    os.replace(tmp, path)


def originals(dist):
    """sha256 que o pacote declara para cada arquivo (RECORD do wheel)."""
    with open(os.path.join(dist, "RECORD"), encoding="utf-8", newline="") as f:
        return {row[0]: row[1] for row in csv.reader(f) if row[1].startswith("sha256=")}


def is_original(text, rel, record):
    digest = base64.urlsafe_b64encode(hashlib.sha256(text.encode()).digest()).decode()
    return record.get("omnigent/" + rel) == "sha256=" + digest.rstrip("=")


def is_patched(path, rel, current, record):
    """Se *current* tem o patch (desta ou de outra versao)."""
    if rel.endswith(".py"):
        return not is_original(current, rel, record)
    # A interface e reescrita pela traducao, entao nao da para comparar com o RECORD.
    if read_or_none(path + HASH) == sha(current):
        return True
    return any(new in current for old, new in EDITS.get(rel, []) if new not in old)


def base_of(path, rel, record):
    """Conteudo atual e o mesmo arquivo sem o patch, que e onde ele deve ser aplicado."""
    current = read(path)
    if not is_patched(path, rel, current, record):
        return current, current
    backup = read_or_none(path + SUFFIX)
    bad = backup is None or (
        not is_original(backup, rel, record)
        if rel.endswith(".py")
        else any(new in backup for old, new in EDITS.get(rel, []) if new not in old)
    )
    if bad:
        sys.exit(
            f"A copia do original de {rel} esta ausente ou contaminada. Nada foi alterado.\n"
            "Para consertar, reinstale o Omnigent e aplique de novo a traducao e o patch:\n"
            '  uv tool install --force --python 3.12 "omnigent[databricks]==0.26.0"\n'
            "  ia-wsl-patch-ui   (ou a traducao seguida de ./instalar.sh)"
        )
    return current, backup


def backed_up(pkg):
    """Arquivos com copia do original, inclusive os de versoes anteriores do patch."""
    for root, _dirs, files in os.walk(pkg):
        for name in files:
            if name.endswith(SUFFIX):
                path = os.path.join(root, name[: -len(SUFFIX)])
                yield path, os.path.relpath(path, pkg).replace(os.sep, "/")


def forget(path):
    for extra in (path + SUFFIX, path + HASH):
        if os.path.exists(extra):
            os.remove(extra)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    if len(args) != 1 or flags - {"--revert", "--dry-run"}:
        sys.exit(__doc__)
    pkg = args[0]
    dist = os.path.join(os.path.dirname(os.path.abspath(pkg)), f"omnigent-{VERSION}.dist-info")
    if not os.path.isdir(dist):
        sys.exit(f"Este patch e so para o Omnigent {VERSION}. Nada foi alterado.")
    record = originals(dist)
    dry = "--dry-run" in flags
    stale = {rel: path for path, rel in backed_up(pkg)}

    if "--revert" in flags:
        restore = []
        for rel, path in stale.items():
            current, base = base_of(path, rel, record)
            restore.append((rel, path, current, base))
        for rel, path, current, base in restore:
            if dry:
                continue
            if current != base:
                write(path, base, path)
                print("restaurado:", rel)
            forget(path)
        return

    out = []
    for rel, edits in EDITS.items():
        path = os.path.join(pkg, rel)
        stale.pop(rel, None)
        current, base = base_of(path, rel, record)
        src = base
        for old, new in edits:
            if src.count(old) != 1:
                sys.exit(f"Trecho esperado nao encontrado em {rel}. Nada foi alterado.")
            src = src.replace(old, new)
        if src != current:
            if rel.endswith(".py"):
                compile(src, path, "exec")
            else:
                check_js(src, rel)
        out.append((rel, path, current, base, src))
    # Arquivos que so uma versao anterior alterava voltam ao original.
    dropped = [(rel, path, *base_of(path, rel, record)) for rel, path in stale.items()]

    for rel, path, current, base, src in out:
        if not dry:
            if read_or_none(path + SUFFIX) != base:
                write(path + SUFFIX, base, path)
            if not rel.endswith(".py"):
                write(path + HASH, sha(src), path)
            if src != current:
                write(path, src, path)
        print("ja aplicado:" if src == current else "alterado:", rel)
    for rel, path, current, base in dropped:
        if not dry:
            if current != base:
                write(path, base, path)
            forget(path)
        print("restaurado:", rel)


main()
