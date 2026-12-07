# 0036. Layout fields: the linear address field is its own record

Status: Accepted
Date: 2026-12-06
Source: Engine structure design §3; conversation of 2026-12-06 (session 27bc2151, message 1566); commit 439120d92

## Context

The inventory writes the page table's linear address field as `{name, letter, kind}` with no description (D22). The engine then read it as the common layout field, so the linear address field took `description`, `values` and the other common keys, and the common field's `description` had become optional (it was required before). Context layout fields (cpuid index, event frame, state record) always have `kind` in the data, while general layout fields have none; one record with an optional `kind` cannot say "required in context, absent in general".

Instruction and EA form fields are written in the YAML as layout field lists (D5), but form fields use `operand` instead of `name` (D7), have no description, take `value` as a word {bitmap, enumeration} and `allowed` as an integer set or a name set; EA fields have no description and take `allowed` as a name list. A shared parent for `letter` alone would group by shape (0051).

## Decision

- The common layout field's `description` is required again, and a layout's `fields` is required; every layout in the data has them.
- The linear address field is a record of its own, `{name, letter, kind: index | offset | sign}`.
- The common layout field's `kind` stays optional. The words it takes depend on the context; where a layout has no `kind`, its fields reject one.
- Instruction form fields and EA form fields are records of their own, not the layout field's record.

Decided by the user: `kind` optional (the builder's recommendation). Form and EA fields as their own records is the builder's call.

## Options considered

The context `kind`:

| Criterion | Optional, as now | Two records, required in context |
|---|---|---|
| Records | One common field record | A field without `kind`, and one with a required `kind` |
| Inventory | Does not say `kind` is required | One common row becomes two records, against the rebuild's direction of merging |
| Cost | A context field missing `kind` is not caught at load | One more record |

## Consequences

- A layout without fields and a field without a description are rejected; a linear address field rejects a description and requires `kind`.
