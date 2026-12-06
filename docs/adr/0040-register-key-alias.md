# 0040. The YAML key `register` is the field `register_`

Status: Accepted
Date: 2026-12-06
Source: Engine structure design ("What the builder decided and what the user chose"); conversation of 2026-12-06 (session 27bc2151, message 1566); commit 439120d92

## Context

pydantic looks a field's default up with `getattr(class, name)`. For a field named `register` this finds the metaclass method `ABCMeta.register` and takes it as the default. A stack record slot or event frame register slot without `register` therefore passed, and a fixed operand without `register` held the method instead of `None`. The slots had this from before; the fixed operand got it when it became one record. The YAML key `register` is in five places: the fixed operand (base and VECTOR), the stack record slot, the event frame slot, and `implicit` and the EA address. pydantic has no setting that prevents it.

## Decision

The Python attribute is `register_` and the YAML key stays `register`, through `Field(alias="register")`. The warning filter in `bedrock.declaration.main`, whose comment was wrong, is removed; the comment above `load` says why.

Decided by the user (the builder's recommendation).

## Options considered

| Criterion | Rename with an alias | Keep the name and guard it |
|---|---|---|
| Change | `register_` with `Field(alias="register")` | Every class with the field, and every closed subclass, writes its default again (`= None` or `= Field()`); `Declaration` gets a hook that rejects, at import, a field whose default is a method |
| Subclasses | Safe: the cause is gone | The same line repeats in each; a missed one is unknown until the guard catches it |
| Cost | Code reads `.register_`, one character off the YAML key; the warning filter goes | Repetition and a hook |

## Consequences

- Tests check that a register slot without `register` is rejected and that a fixed operand without it has `None`.
- Any other YAML key named like a metaclass attribute needs the same treatment.
