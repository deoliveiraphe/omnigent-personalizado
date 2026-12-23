<p align="center"><img src="assets/icone.svg" width="128" alt="Ícone do Omnigent personalizado"></p>

# Omnigent Personalizado

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![Omnigent 0.26.0](https://img.shields.io/badge/Omnigent-0.26.0-111827?style=flat-square)
![WSL 2](https://img.shields.io/badge/Ambiente-WSL_2-0078D6?style=flat-square)
[![Licença MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT_%2F_Apache--2.0-green?style=flat-square)](LICENSE)

Personalizações que usamos por cima do [Omnigent](https://pypi.org/project/omnigent/) **0.26.0**.

> **Este repositório não é o código do Omnigent.** O Omnigent é instalado normalmente, e aqui ficam só as nossas mudanças: um patch que altera vinte e três arquivos do pacote instalado, mais alguns scripts. Projeto pessoal, sem vínculo com os autores do Omnigent.

## O que muda em relação ao original

| Mudança | Omnigent 0.26.0 original | Com este repositório |
|---|---|---|
| Passar a conversa para outro agente pelo campo de mensagem | Só pelo menu ⋯ → Bifurcar | **Trocar de agente…** no menu do modelo e no do host |
| Saber quais agentes estão prontos ao trocar | A lista mostra todos, sem distinção | **✓** verde nos conectados; nos outros, "não instalado", "falta conectar" etc., conforme o host escolhido |
| Ordenar a lista de sessões | Escondido no filtro, em inglês, sem ordem por nome | Botão **Ordenar** na barra lateral: Atualização, Criação, **Nome (A–Z)** ou Manual. Menu do filtro em português |
| Instalar e conectar agentes em Configurações > Harnesses | Desligado (`harness_install`) | Ligado |
| Bifurcar uma sessão (ex.: Claude) para o Antigravity | O histórico aparece na tela, mas o agente começa sem contexto | O agente recebe a conversa anterior |
| Usar o Antigravity numa pasta nova | O `agy` pergunta no terminal se você confia na pasta, e a primeira mensagem falha | A pasta da sessão já entra como confiável, só naquela sessão, como o Omnigent faz com o Claude |
| Modos de permissão no Antigravity | Só "Perguntar sempre" ou "Ignorar permissões", sem seletor durante a sessão | Seletor com os mesmos quatro modos do Claude (**Manual**, **Automático**, **Aceitar edições** e **Plano**), tanto ao criar a sessão quanto durante a conversa |
| Seletor de modelos no Antigravity | Sem seletor na interface (usa apenas o modelo padrão do `agy`) | Lista dinamicamente todos os modelos da sua conta (`agy models`, ex.: Gemini Neon, Carbon, Helium, Hydrogen, Orchestrator, Claude Opus/Sonnet), tanto ao criar/bifurcar a sessão quanto durante a conversa, com sincronização com `/model` no terminal |
| Escolher a versão exata do modelo do Claude | Só apelidos genéricos ("Opus", "Sonnet"); a versão fica escondida | Cada modelo aparece com a versão (**Sonnet 5.5**, **Opus 5.6**, **Fable 5.2**…) e é lançado pelo id exato. Versões que o `claude` não lista (ex.: 5.6) vêm de `~/.config/omnigent-personalizado/claude-models.json`, que você edita |
| Esforço por modelo no Claude | Lista fixa de níveis, igual para todos os modelos | Só os níveis que o modelo aceita (ex.: Opus 4.6 sem `xHigh`), tanto na nova sessão quanto no campo de mensagem |
| Modelo e esforço para agentes (Polly, Debby) na nova sessão | Só dá para trocar o SDK; modelo apenas depois da primeira mensagem | Escolhidos antes de começar, quando o agente usa o Claude SDK; valem só para o agente principal. Na lista, o link "Editar" virou **Modelo e esforço**, sempre visível |
| Família e esforço do Antigravity | Cada combinação ("Gemini Neon (High)") é uma linha | Uma linha por família (Neon, Carbon, Helium, Hydrogen, Orchestrator, Claude…) e o **esforço** como escolha separada, só com os níveis da família; família nova aparece sozinha |
| Trocar de máquina uma sessão do Antigravity | A conversa fica na máquina antiga | O histórico é reenviado na máquina nova |
| Respostas do `agy` 1.6 na interface | Não aparecem: o `agy` passou a usar HTTP local e o Omnigent só tenta HTTPS | Aparecem; HTTPS continua funcionando |
| Uso do Antigravity na aba **Uso** | Mostra "Indisponível" porque o serviço do coletor roda sem `~/.local/bin` no `PATH` e não encontra o `agy` | `ia-wsl-collector-run` inclui `~/.local/bin` no `PATH` e os limites do `agy` passam a aparecer |
| Mais de uma conta do Claude no mesmo computador | Um host por instalação | Cada conta aparece como outra máquina |

"Trocar de host…" e "Bifurcar sessão" **já existem no Omnigent**. O patch faz com que funcionem direito com o Antigravity e põe um atalho para a bifurcação no campo de mensagem.

### Outras personalizações, que ficam no `ia-wsl`

A tradução pt-BR da interface, a aba **Uso** e a instalação completa no WSL estão em [deoliveiraphe/ia-wsl](https://github.com/deoliveiraphe/ia-wsl). Este repositório parte dessa instalação.

## Como usar

- **Trocar de máquina:** no campo de mensagem, clique no nome do host e em **Trocar de host…**. A sessão continua a mesma.
- **Passar para o Antigravity (ou outro agente):** no campo de mensagem, clique no modelo (ex.: "Opus") ou no host, depois em **Trocar de agente…**, e escolha em **Agente**. É criada uma sessão nova com o histórico, e a original fica intacta. O Omnigent não permite trocar o agente dentro da mesma sessão.
- **Modos de permissão no Antigravity:** escolha **Manual**, **Automático** (padrão em sessões novas), **Aceitar edições** ou **Plano** ao criar a sessão ou pelo seletor no campo de mensagem durante a conversa. O seletor acompanha mudanças feitas direto no terminal (`Shift+Tab`). Enquanto houver uma aprovação pendente no chat, a troca fica bloqueada; sessões abertas com "Ignorar permissões" não trocam de modo.
- **Escolher o modelo do Antigravity:** ao criar uma sessão (em **Editar** no menu do agente Antigravity) ou durante a conversa (clicando no seletor de modelo no campo de mensagem), escolha qualquer modelo disponível na sua conta (agrupados em **Google** e **Anthropic**). A troca durante a conversa aplica `/model <id>` no `agy` sem reiniciar a sessão, e mudanças feitas diretamente no terminal também atualizam a interface.
- **Escolher a versão e o esforço:** na nova sessão e no campo de mensagem, escolha o modelo (com a versão) e, ao lado, o **esforço**. Para o Claude, o `claude` informa os modelos e esforços da conta; versões que ele não devolve entram pelo arquivo `~/.config/omnigent-personalizado/claude-models.json` (criado na instalação se não existir, nunca sobrescrito). Exemplo de linha: `{ "id": "claude-opus-5-6" }`, e `"efforts": ["low", "high"]` se a versão aceitar só alguns níveis. Para o Antigravity, família e esforço vêm do `agy models`.
- **Ordenar as sessões:** na linha **Projetos** (ou **Sessões**) da barra lateral, clique em **Ordenar**. A escolha fica salva no navegador. As fixadas mantêm a própria ordem.
- **Instalar ou conectar um agente:** em **Configurações > Harnesses**, escolha a máquina e o agente.
  - Instalação por clique: Claude Code, Codex, OpenCode, Pi e Qwen Code.
  - Os demais (Devin, Cursor, Hermes etc.) precisam ser instalados pelo terminal.
- **Adicionar outra conta do Claude como máquina:**
  ```bash
  ia-wsl-claude-perfil claude-2   # cria a máquina
  ia-wsl-login claude-2           # faz o login da conta
  ```

## Instalar

Requisitos: Omnigent 0.26.0 instalado pelo [ia-wsl](https://github.com/deoliveiraphe/ia-wsl) (Python 3.12, `uv`, `node` e systemd de usuário).

```bash
git clone git@github.com:deoliveiraphe/omnigent-personalizado.git
cd omnigent-personalizado
./instalar.sh
```

O instalador não reinicia nada. Para as mudanças valerem, rode o comando abaixo **num terminal fora do Omnigent**, porque ele derruba as sessões abertas:

```bash
systemctl --user restart omnigent.service omnigent-host.service 'omnigent-host@*.service'
```

- **Desfazer o patch e a opção de instalar agentes:** `./instalar.sh --reverter` e reinicie. Os scripts continuam instalados; os que foram substituídos ficam salvos como `.bak`.
- **Depois de reinstalar o Omnigent:** rode `./instalar.sh` de novo.
- **Atualizar o patch:** rode o `./instalar.sh` novo; ele parte sempre do arquivo sem patch, então uma edição feita à mão nesses arquivos é desfeita.
- **"A cópia do original está contaminada":** versões anteriores podiam gravar um arquivo já alterado como original. Reinstale o Omnigent e aplique de novo:
  ```bash
  uv tool install --force --python 3.12 "omnigent[databricks]==0.26.0"
  ia-wsl-patch-ui
  ```
  Se o `ia-wsl-patch-ui` não aplicar o patch, rode `./instalar.sh`. A aba Uso volta com a atualização do IA-wsl.
- **Depois de rodar `ia-wsl-patch-ui`** (tradução): rode `./instalar.sh` de novo, porque ele refaz a interface sem a opção "Trocar de agente…".
- **Outra versão do Omnigent:** o patch se recusa a rodar e não altera nada. Ele precisa ser revisto para cada versão.

## Limitações

- **Logout:** o Omnigent só percebe no próximo reinício do host.
- **Login do Antigravity:** não vai junto com o repositório; faça `agy login` em cada máquina e depois reinicie o host.
- **Confiança na pasta:** abrir uma sessão do Antigravity equivale a responder "Yes, I trust this folder" para a pasta escolhida. Não abra sessões em pastas com conteúdo de origem duvidosa.
- **Histórico enviado:** só o texto das mensagens, sem as ações das ferramentas, limitado aos últimos 200 mil caracteres.
- **`agy` se atualiza sozinho:** uma versão futura pode exigir novo ajuste. O teste foi feito com a 1.6.1.
- **Nome (A–Z):** carrega todas as sessões para ordenar, até cerca de 500 por lista.
- **Versões do Claude fora do catálogo do `claude`:** dependem do arquivo `claude-models.json`; se a conta não tiver a versão, o `claude` recusa na hora de iniciar. Esforços de versões listadas só no arquivo herdam os da família, a menos que a linha traga `efforts`.
- **Cache do navegador:** o patch manda o navegador revalidar a interface a cada carga. Quem já abriu o Omnigent antes precisa limpar o cache uma vez (DevTools → segurar o botão de recarregar → **Esvaziar cache e atualização forçada**).
- **Modelo para agentes:** só o Claude SDK informa a lista; com outro SDK a sessão usa o modelo padrão. Dentro da sessão, o botão do agente mostra o id (`claude-sonnet-5-6`) em vez do nome.
- **Antigravity:** o esforço só aparece quando o modelo escolhido é conhecido; famílias sem sufixo de esforço (Orchestrator) não mostram o controle.

## O que foi testado

Em 21/12/2026, numa cópia isolada do Omnigent 0.26.0 com o `agy` 1.6.1 real:

- Depois da bifurcação de uma sessão do Claude, o Antigravity lembrou uma informação que só existia no histórico, e a resposta apareceu na sessão.
- Numa pasta nunca usada, a primeira mensagem foi entregue sem a pergunta de confiança.
- Depois da troca de máquina, ele manteve o contexto da conversa. As duas máquinas eram hosts no mesmo computador.
- "Trocar de agente…" abriu a janela pelos dois menus, e a sessão nova foi criada com o Antigravity (Chrome).
- "Ordenar": nomes com acento e número na ordem certa, escolha mantida ao recarregar, e pasta com 30 sessões ordenada por inteiro (Chrome).
- O ✓ e os avisos mudaram conforme o host escolhido na janela (dois hosts).
- O Pi foi instalado pela rota que a interface usa. O login de contas pela interface não foi testado.
- Modos de permissão do Antigravity: troca em tempo real com o `agy` real (Manual pediu aprovação no chat, Aceitar edições criou arquivo sem perguntar, Plano refletiu na interface, e a troca foi bloqueada enquanto havia aprovação pendente).
- Seletor de modelos do Antigravity: listagem pré-lançamento e por sessão dos 23 modelos reais de `agy models` (17 Google + 6 Anthropic), criação com `--model gemini-4-carbon-high`, troca ao vivo via interface web (Chrome) e API em ~0,4 s (`gemini-helium-medium` e `gemini-4-neon-high`), rollback em modelo inválido e sincronização terminal → interface (`/model claude-opus-5-5-high`).
- `--reverter` devolveu os vinte e três arquivos exatamente como eram.

Não foi testada a troca de máquina em sessões do Claude nem a bifurcação para outros agentes.

O teste de atualização roda em cópias e usa a tradução do IA-wsl: `tests/atualizacao.sh`.

## Arquivos

| Caminho | Função |
|---|---|
| `instalar.sh` | Instala tudo ou reverte o patch |
| `patches/troca-agente/apply.py` | Patch do Antigravity e da opção no menu (tudo ou nada, com backup) |
| `bin/ia-wsl-claude-perfil` | Cria uma máquina extra para outra conta do Claude |
| `bin/ia-wsl-agy-token` | Liga `antigravity-oauth-token` ao arquivo que o `agy` grava (`-unified`), para o Antigravity logado aparecer como configurado em qualquer máquina |
| `bin/ia-wsl-host-reload` | Reinicia o host só quando surge um login novo; a renovação de token não derruba mais as sessões ("Runner disconnected unexpectedly") |
| `bin/ia-wsl-host-run`, `bin/ia-wsl-login`, `bin/ia-wsl-collector-run` | Versões dos scripts do `ia-wsl` com suporte a perfis e `PATH` com `~/.local/bin` no coletor de uso |
| `systemd/` | Serviços das máquinas extras e a opção de instalar agentes |
| `assets/` | Ícone e imagem de capa do repositório |

Nenhum token, senha ou configuração de conta deve entrar aqui. Os logins ficam só na máquina.

---

## Fluxo de Branches

Este repositório adota o fluxo padrão com branches protegidas:

- **`main`** — versão estável / produção (protegida contra push direto e force-push)
- **`dev`** — branch de integração e desenvolvimento contínuo (protegida)
- **`feat/*`**, **`fix/*`**, **`docs/*`**, **`chore/*`** — branches de trabalho criadas a partir de `dev` e integradas via Pull Request

---

## Licença

O Omnigent é Apache-2.0. O patch contém trechos do código dele, por isso a licença e o NOTICE originais estão em [`licenses/`](licenses/).

Os scripts e documentação originais deste repositório são distribuídos sob a licença **MIT** ([LICENSE](LICENSE)).
