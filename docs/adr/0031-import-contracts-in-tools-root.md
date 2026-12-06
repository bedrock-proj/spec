# 0031. The import contract code is in its own `tools/` root

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session b32f3130, messages 453–1199, where this was ADR-3); engine structure design §1

## Context

The custom import-linter contracts (a module imports only the extensions its `extension.yaml` depends on; the instruction set knows no object file format) were in `bedrock.isa.import_contract`. They import `importlinter` and `grimp`, tools of the lint group that are not project dependencies. The code reads `extension.yaml` as `ExtensionDeclaration`, so it does need the ISA. Its `package.py` has functions and constants and no main type.

## Decision

The contract code moves to a source root of its own, `tools/`, as `bedrock.import_contract`, which is not put in the wheel. It still reads `extension.yaml`. The functions in `package.py` move with it and stay functions, since only the two contracts use them.

Decided by the user (B), keeping the reading of the YAML file as it is.

## Options considered

| Criterion | A. Keep it in `bedrock.isa` | B. Move it to a tool root |
|---|---|---|
| Complexity | None | One more root; 4 path lists in pyproject change |
| Cost | 0 | 3 files and 3 tests move |
| Scalability | Lint tool code mixed into the ISA package | Fits the directory-per-action rule |
| Familiarity | `bedrock.isa` installed alone cannot import the module; only `lint-imports` calls it now | The path says it is for lint |

## Consequences

- `pyproject.toml` lists `tools/` among the roots and names the two custom contract types from `bedrock.import_contract`.
