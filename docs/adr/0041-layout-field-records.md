# 0041. Layout fields: the linear address field is its own record, and the frame has no bound

Status: Accepted
Date: 2026-12-06
Source: Engine structure design §3; conversation of 2026-12-06 (session 27bc2151, message 1566); commit 439120d92

## Context

The inventory writes the page table's linear address field as `{name, letter, kind}` with no description (D22). The engine then closed the common layout field for it, so the linear address field took `description`, `values` and the other common keys, and the common field's `description` had become optional (it was required before). The layout frame `BitLayoutDeclaration[F]` had the common field as its bound. Context layout fields (cpuid index, event frame, state record) always have `kind` in the data, while general layout fields have none; one frame `kind: KindT | None = None` cannot say "required in context, absent in general".

Instruction and EA form fields are written in the YAML as layout field lists (D5), but form fields use `operand` instead of `name` (D7), have no description, take `value` as a word {bitmap, enumeration} and `allowed` as an integer set or a name set; EA fields have no description and take `allowed` as a name list. A subclass cannot redeclare a field's type (0033), and a base class for a shared `letter` alone would group by shape (0032).

## Decision

- The common layout field's `description` is required again, and a layout's `fields` is required; every layout in the data has them.
- The linear address field is a record of its own, `PageTableLinearAddressBitLayoutFieldDeclaration {name, letter, kind: index | offset | sign}`.
- The layout frame's field parameter `FieldT` is covariant with no bound; the frame reads none of the field's keys.
- The common layout field's `kind` stays optional: one open frame `GenericBitLayoutFieldDeclaration[KindT]` with `kind: KindT | None = None`, closed with `Never` where there is no `kind`.
- Instruction form fields and EA form fields are records of their own (`InstructionFormFieldDeclaration`, `EaFormFieldDeclaration`), not children of the layout field.

Decided by the user: no bound, and `kind` optional (both the builder's recommendations). Form and EA fields as their own records is the builder's call.

## Options considered

The bound:

| Criterion | No bound | A `{name, letter}` base class |
|---|---|---|
| Classes | None added | One added; the common field and the linear address field inherit it, and it is the bound |
| Cost | A wrong argument such as `BitLayoutDeclaration[int]` passes type checking | The only code using the base is the bound |

The context `kind`:

| Criterion | Optional, as now | Two classes, required in context |
|---|---|---|
| Classes | One common field class | A field without `kind`, and an open frame inheriting it with required `kind: KindT` |
| Inventory | Does not say `kind` is required | One common row becomes two classes, against the rebuild's direction of merging |
| Cost | A context field missing `kind` is not caught at load | One more class |

## Consequences

- This replaces D22's first engine change, which split the common field into a name-and-letter type and a described subtype (0024).
- Tests check that a layout without fields and a field without a description are rejected, and that a linear address field rejects a description and requires `kind`.
- Amended by 0047: the layout frame's field type parameter now has a Protocol bound (`name`, `letter`) and a default; the "no bound" above no longer holds.
