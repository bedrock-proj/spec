# 0056. A file's declaration holds the references written in its file

Status: Accepted
Date: 2026-12-06
Source: Design "3단계: 노드 트리" (working document), decision 5b; conversation of 2026-12-06 (session 4919038d)

## Context

In the step-3 design the user chose F3: every reference is resolved by some node code, and a reference that no code resolves is an error. Step 3 must therefore know every reference in the specification, and the file each one is written in.

Engine code cannot find the references by walking a declaration's fields: `model_fields`, `getattr` and the like are rejected (0054). While a file is validated, pydantic gives a validator only its `ValidationInfo`: the config, the validation context, the data validated so far, the field name and the mode. It does not give the location of the value inside the file. The validation context is already one per file (0055), and the means of collecting in it is that of 0042 and 0044.

## Decision

Each declaration read from a file holds the references written in that file. A reference adds itself to its file's list while it is validated, through that file's validation context, and `read_declaration` hands the list to the file's declaration, which keeps it in a pydantic `PrivateAttr` (a frozen model accepts one) and gives it as the read-only `references`. Only the declaration validated from the file takes the list, never a declaration nested inside the file. A declaration with no file holds none. `load` returns what it did, and its callers do not change.

The user rejected the three options below and proposed that a declaration hold its own references ("자기 레퍼런스 자기가 들고 있으면 되잖아"). The builder proposed the shape: a list in each file's context, handed to the file's declaration as a `PrivateAttr`, with `load` unchanged. The user answered "그렇게 해". Decided by the user; the shape is the builder's proposal, which the user approved.

## Options considered

The user was shown three ways for `load` to give the references, A to C, and rejected them; D is what the user proposed:

| Criterion | A. A separate function returns the declaration and the references | B. `load` returns the declaration and the references | C. `load` fills a list its caller passes in | D. Each file's declaration holds its references |
|---|---|---|---|---|
| Callers changed | None | Every file that calls `load` (76 files, 144 calls) | None | None |
| Functions added | One | None | None | None; `DirectoryDeclaration` gets `references` and `hold` |
| How the list goes out | Returned by the new function beside the declaration | Returned by `load` beside the declaration | Through an argument; dropped when none is passed | Held by each file's declaration; `load` returns only the declaration |
| Where the list lives | Beside the root declaration, one for every file read, each reference with its file | As A | In the caller, as A | In each file's declaration; a reference's file is the declaration that holds it |

## Consequences

- Step 3 takes a file's references when it builds that file's node. A reference's file is the declaration that holds it; its place inside the file is not recorded.
- A reference validated in a union branch that pydantic then discards would be held although the declaration does not keep it. `tools/tests/specification_tree.py` checks, for every file the nine starting points read, that its declaration holds exactly the reference objects in its own data, by identity, and as many as the file's `!ref` values: 4,709 in all.
- pydantic's `==` compares private attributes. A declaration read by `load`, or by `validate` at a directory, has taken its references, even none, and is not equal to the same data validated without a directory, which has taken none.
- The builder made these calls while building, and the user confirmed them on 2026-12-06 after the final review:
  - `validate` with a directory hands the list to the declaration it validated when that is a `DirectoryDeclaration`; without a directory nothing is held.
  - `references` gives the references in the order they were validated.
  - `hold` raises when the declaration already holds its references, so a loaded declaration's references are not replaced.
  - `DeclarationReading.context(references)` takes the file's list, and `DeclarationReading.references(info)` gives it to a reference's validator.
  - `DirectoryDeclaration.hold(references)` is a public method: pyright strict reports a private attribute set from outside its class. `hold` and `references` are two more names that a YAML key cannot be a field for; no file has either key.
  - `bedrock.declaration.reading` imports `SpecificationReferenceDeclaration` under `TYPE_CHECKING`, and `validate` imports `DirectoryDeclaration` when it runs, to break the import cycles with `bedrock.declaration.main`.
