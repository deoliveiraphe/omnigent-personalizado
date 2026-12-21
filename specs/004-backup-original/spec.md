# Feature Specification: Atualizar o patch sem estragar o original

**Feature Branch**: `fix/backup-original`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "vamos corrigir os defeitos"

## Problema

Atualizar o patch com `instalar.sh` sobre uma versão anterior pode aplicar o mesmo bloco duas vezes
e gravar o arquivo já alterado como "original". Reproduzido em `bridge.py`: nas versões `02c15ef`,
`6a5ba9c` e `0c81a9b`, o bloco aparece 1, 2 e 3 vezes, e a cópia `.orig-troca-agente` passa a
conter o patch. Depois disso, `--reverter` não devolve o arquivo original (fere o princípio I).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Atualizar dá o mesmo resultado que instalar do zero (Priority: P1)

**Independent Test**: aplicar as versões em sequência numa cópia limpa e comparar com a aplicação
direta da última.

**Acceptance Scenarios**:

1. **Given** uma versão anterior aplicada, **When** roda o `instalar.sh` novo, **Then** os arquivos
   ficam idênticos aos de uma instalação nova.
2. **Given** essa atualização, **When** roda `--reverter`, **Then** os arquivos voltam ao que eram
   antes do primeiro patch.

### User Story 2 - Instalação já contaminada é avisada (Priority: P2)

Quem já tem um "original" estragado fica sabendo como consertar.

**Independent Test**: preparar uma cópia contaminada e rodar o `instalar.sh`.

**Acceptance Scenarios**:

1. **Given** uma cópia "original" que não é a do pacote, **When** roda o `instalar.sh`, **Then**
   nada é alterado e a mensagem diz como reinstalar o Omnigent e aplicar de novo.

### Edge Cases

- Tradução reaplicada antes do patch: a interface nova passa a ser a base.
- Omnigent reinstalado: as cópias antigas não podem sobrescrever o pacote novo.
- Arquivo alterado à mão depois do patch.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Atualizar MUST produzir os mesmos arquivos que uma instalação nova da mesma versão.
- **FR-002**: Um arquivo já alterado MUST NOT ser gravado como original.
- **FR-003**: Um original contaminado MUST ser detectado; nesse caso nada é alterado.
- **FR-004**: `--reverter` MUST devolver os arquivos anteriores ao patch.
- **FR-005**: Continua valendo tudo ou nada.

## Success Criteria *(mandatory)*

- **SC-001**: Atualizar a partir de qualquer versão publicada resulta em zero diferenças para a
  instalação direta.
- **SC-002**: Após `--reverter`, zero diferenças para o estado anterior ao patch.

## Assumptions

- Alvo continua sendo o Omnigent 0.26.0.
- O conserto de uma instalação contaminada é reinstalar o pacote, sem reparo automático.
