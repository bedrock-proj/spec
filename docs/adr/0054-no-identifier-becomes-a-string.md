# 0054. No identifier becomes a string, checked by a test in `tools/`

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session 4919038d), step 3 design

## Context

Designing step 3, the builder derived file locations from names in the code: a node's field name as the file name, a plural `-s` rule for list files, and the presence of a file for its kind. The user rejected locations judged by names or by a file's presence: a declaration that needs another file holds that file's declaration type and relative location. To keep such designs from being written at all, code that turns an identifier into a string, or a string into an identifier, is rejected.

Ruff's `banned-api` was tried: it rejects an imported function such as `typing.get_type_hints`, but not `getattr`, `vars` or an attribute access such as `Model.model_fields` or `cls.__name__`.

## Decision

`bedrock.identifier_string` in `tools/` reads every Python file of the wheel's engine packages and of `tools/bedrock` with `ast`, and reports:

- the attributes `__name__`, `__qualname__`, `__module__`, `__annotations__`, `__dict__`, `get_type_hints`, `model_fields`, `model_fields_set`, `model_computed_fields`;
- the names `__name__`, `getattr`, `setattr`, `hasattr`, `delattr`, `vars`, `dir`;
- imports of `importlib` and `inspect`, and of `dataclasses.fields`, `operator.attrgetter`, `operator.methodcaller`.

A pytest test asserts that the engine has none. Tests are not checked. There are no exceptions; `KeyDiscriminator.__name__`, which pydantic reads, writes its class name as a literal.

Decided by the user (B).

## Options considered

| Criterion | A. semgrep rules | B. An `ast` checker in `tools/` | C. ruff `banned-api` only |
|---|---|---|---|
| Catches | The whole list | The whole list | Imported functions only |
| New dependency | semgrep (a large binary wheel) | None | None |
| Code kept | A rules file | The checker and its tests | A few settings |
| Runs | An eighth check command and CI step | Inside pytest | Inside ruff |

## Consequences

- pydantic reading a field name as a YAML key is pydantic's own behaviour and is not checked.
- The checker matches names, not types: any attribute called `model_fields` is rejected.
- Still open: the extension directory name to package rule (0030, 0036, `bedrock.import_contract.package`) turns a string into a package name with plain string code, which the checker does not see.
