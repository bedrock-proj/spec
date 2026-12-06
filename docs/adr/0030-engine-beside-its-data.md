# 0030. The engine code sits beside the data it reads

Status: Accepted
Date: 2026-12-06
Source: Engine structure design ("Directory layout", "Package names", §1); conversation of 2026-12-06 (session a37913f7, messages 138–204, 369–426 and 467–475)

## Context

The engine was deleted and is written again. Its code needs a place in the repository and package names. `memory_order.yaml` exists in both `isa/` and `c/abi/` with different schemas. Most extension YAML uses the base's kinds; `extension`, `float_condition` (FP) and `landing` (CFI) exist only in extensions. "Module" means the base and each extension together.

## Decision

- Each specification and each module has its own engine root beside its data: `isa/engine/`, `isa/extensions/<name>/engine/`, `elf/engine/`, `c/abi/engine/`, and `engine/` for the common types. The base follows the same shape as an extension. An extension that adds nothing to the base and has no kind of its own (WAIT) has no engine directory.
- An extension's package is its directory name in lower case: `bedrock.fp`, `bedrock.vector`. The base is `bedrock.isa`, the ELF ABI `bedrock.elf`.
- The common package is `bedrock.declaration` and the C ABI package `bedrock.c_abi` (`/` becomes `_`).
- There is no `__init__.py`; every directory is a namespace package (mypy `explicit_package_bases`). A directory's main type is in its `main.py`.

Decided by the user: the layout beside the data (B), keeping the base clean and giving each extension only its own knowledge, the same shape for the base, and ELF and C ABI each under their own directory; the lower-cased directory name as package; `main.py` in place of `__init__.py`. The names `bedrock.declaration` and `bedrock.c_abi` and having no `__init__.py` are the builder's call.

## Options considered

Layout. The builder first recommended A; the user argued for B.

| Criterion | A. One `engine/` at the top | B. An `engine/` beside each specification and module |
|---|---|---|
| Source roots | 1 | One per specification and per extension with code |
| Model of `isa/…/form.yaml` | `engine/bedrock/isa/form.py` | `isa/engine/bedrock/isa/form.py` |
| Taking a specification directory away | Its code stays in `engine/` | Its code goes with it |
| Kinds only extensions have | Inside `isa/` in `engine/` | Beside that extension |
| Adding or removing an extension | Its code in `engine/` is handled separately | One directory |

Package names:

| Criterion | 1. `bedrock.fp` | 2. `bedrock.isa.extensions.fp` | 3. `bedrock.FP` |
|---|---|---|---|
| Data path to package | Extension name in lower case | The path, extension name in lower case | The name as is |
| Name clashes | If an extension is named `isa`, `elf`, `c_abi` or `schema` | None | None in practice (case differs) |
| Namespace packages | `bedrock` only | `bedrock`, `bedrock.isa`, `bedrock.isa.extensions` | `bedrock` only |
| PEP 8 (lower-case packages) | Yes | Yes | No |

The user then asked about putting every root's files into one `bedrock` package:

| Criterion | 1. `bedrock.fp.…` | 4. One `bedrock.…` |
|---|---|---|
| Import | `from bedrock.fp.instruction import …` | `from bedrock.instruction import …` |
| File name clashes | Only within a module | Across all roots: `isa` and `c/abi` `memory_order` now; each extension's instruction needs its own file name, so the module name moves into the file name |
| Same file name in two roots | Cannot happen | Python silently imports one; mypy reports a duplicate module |
| "The base knows no extension" contract | import-linter forbids `bedrock.isa` importing `bedrock.fp` | Wildcards work by segment, so names cannot tell modules apart; list every file or write a contract that reads directories |
| Which module a file is in | In the import path | Only from the file system |

The user then chose the lower-cased directory name.

## Consequences

- import-linter contracts can name module packages (0031).
- The loader picks an extension's root node type by the directory-name-to-package rule (0036).
