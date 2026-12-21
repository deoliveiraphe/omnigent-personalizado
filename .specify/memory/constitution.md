# Omnigent Personalizado Constitution

## Core Principles

### I. Patch Atômico e Reversível (NON-NEGOTIABLE)
Todas as alterações sobre o pacote instalado do Omnigent **0.26.0** devem viver em `patches/troca-agente/apply.py` como substituições exatas (contagem == 1), validadas por sintaxe (`compile()` para Python e `node --check` para JavaScript) antes de qualquer escrita em disco. Cada arquivo alterado mantém backup `.orig-troca-agente`, garantindo operação tudo-ou-nada, idempotência e reversão completa com `--revert` / `./instalar.sh --reverter`.

### II. Segurança de Ambiente e Privacidade
Nenhum token, credencial, chave de API, sessão real ou dado pessoal pode entrar no repositório ou nos arquivos de especificação. O patch nunca altera os arquivos originais do cache do `uv` via hardlink (escreve em `.tmp` e usa `os.replace()`), e só mexe nas configurações isoladas da sessão quando atua sobre o `agy`.

### III. Compatibilidade Estrita com Omnigent 0.26.0 e `ia-wsl`
O patch valida a existência de `omnigent-0.26.0.dist-info` antes de alterar qualquer arquivo e deve coexistir com a tradução pt-BR do `ia-wsl` (aplicado após `ia-wsl-patch-ui`) e com a extensão `omnigent-uso`.

### IV. Verificação em Cópia Isolada Antes da Instalação Real
Nenhuma alteração do patch é aplicada no Omnigent de produção do usuário antes de ser testada em cópia isolada do pacote (aplicação, sintaxe, comportamento real com `agy` / interface quando aplicável e reversão limpa com `--revert` devolvendo os arquivos ao estado original).

### V. Desenvolvimento Guiado por Especificação (SDD) e Simplicidade
Novas funcionalidades seguem o fluxo Spec Kit (`constitution` → `specify` → `plan` → `tasks` → `analyze` → `implement`) em branches `feat/*` ou `fix/*` a partir de `dev`, integradas via Pull Request para `dev` (e depois `dev` → `main`). Preferir reaproveitar contratos e rotas existentes do Omnigent em vez de inventar protocolos paralelos.

## Constraints & Technical Standards

- **Runtime alvo**: WSL 2 (Ubuntu), Python 3.12 (`uv`), Node.js (validação JS), systemd de usuário.
- **Alvo do patch**: Omnigent `0.26.0` e `agy` CLI (`1.6.x`).
- **Sem dependências externas novas**: `apply.py` e os scripts auxiliares usam apenas biblioteca padrão do Python / Bash.
- **Documentação sincronizada**: toda nova funcionalidade atualiza `README.md` (tabela de mudanças, instruções de uso, limitações, evidência de testes e contagem de arquivos no patch).

## Development Workflow

- Branches protegidas: `main` (produção) e `dev` (integração). Todo trabalho acontece em `feat/*`, `fix/*`, `docs/*` ou `chore/*` a partir de `dev`.
- Commits claros em português (padrão Conventional Commits adotado no repositório).
- O instalador `./instalar.sh` nunca reinicia serviços sozinho; o reinício fica a cargo do usuário em terminal fora do Omnigent para evitar derrubar sessões ativas.

## Governance

Esta constituição orienta todas as especificações, planos, tarefas e revisões de PR em `omnigent-personalizado`. Qualquer desvio exige justificativa explícita na seção de complexidade do plano (`plan.md`).

**Version**: 1.0.0 | **Ratified**: 2026-12-21 | **Last Amended**: 2026-12-21
