# 0047. The layout field type parameter has a Protocol bound and a default

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commit 3227cfe8d

## Context

The layout check (0045) reads each field's `letter` and `name`, so the layout frame `GenericBitLayoutPatternDeclaration[FieldT]` needs a field type parameter that mypy knows has them. 0041 gave the parameter no bound, since the frame then read none of the field's keys. The page table's linear address field (D22) is a record of its own (0041) but also has `letter` and `name`.

pydantic 2.12.5 raises `PydanticSchemaGenerationError` at class definition when a generic model's TypeVar has only a Protocol bound (reproduced). The list collection type (`type ListCollection[ItemT: Named] = Annotated[…]`, 0046) does not have this problem.

## Decision

`FieldT` has the Protocol `BitLayoutField` (`name`, `letter`) as its bound and the common layout field `BitLayoutFieldDeclaration` as its default (PEP 696). The `BitLayoutDeclaration` alias has the same bound and default. A spike passed pydantic 2.12.5 at run time, mypy strict and pyright.

Decided by the user (마).

## Options considered

| Criterion | 가. `arbitrary_types_allowed` for this frame only | 나. `__get_pydantic_core_schema__` on the Protocol | 다. The union of the real field types as the bound | 라. No bound, with `cast` | 마. Protocol bound and `default=<a real field type>` |
|---|---|---|---|---|---|
| mypy sees `letter` and `name` | Yes | Yes | Yes | No | Yes |
| Cost | Departs from the common configuration | Run-time workaround code | The common frame imports the page table field type | Static types lost | One `default`, used only when the frame is used without a parameter (PEP 696) |

## Consequences

- Amends 0041: the frame's field parameter has a bound, and the frame reads `letter` and `name`. A wrong argument such as `GenericBitLayoutPatternDeclaration[int]` now fails type checking.
