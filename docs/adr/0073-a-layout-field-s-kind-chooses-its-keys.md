# 0073. A layout field's kind chooses its keys

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, bit layout)

## Context

A layout is `{pattern, fields}`. Every field has `name`, `letter` and `description` (the page table's `linear_address`, a type of its own, has no `description`, D22). Some layouts give a field a `kind` word (0015, 0056): CPUID index fields (`number`, `predicate`), record fields (`event_code`, `frame_size`, `frame_type`, `presence`, `value`), and page table descriptor fields (`selector`, `frame`, `next_table`). The other keys of a field depend on its kind: `presence` always has `slots` and `initial`; `value` always has `state`; `number` may have `allowed`, `value` and `tbd`. `values` (named values) is on fields with no kind and on `number` fields. A layout's `pattern` holds letters and `_`.

## Decision

- `BitLayout<Kind>` is `{pattern: BitPattern, fields: ListCollection<LayoutField<Kind>>}`. `Kind` defaults to `Nothing` (0076): a layout with no kinds fails on a `kind` key.
- `LayoutField<Kind>` is `{letter, description, values?, kind?}`, its `kind` flattened. `Kind` is a branch chosen by the tag `kind`, as a form item's `kind` is (0062), and a branch holds that kind's keys: `PresenceField {slots: Set<Slot>, initial}`, `ValueField {state: Register}`, `NumberField {allowed?, value?, tbd?}`.
- A reference to a layout field has the field's type: `availability` and `required_cpuid` point at CPUID index fields and are `LayoutField<index::Kind>`.

The builder's calls, following 0062 and the data: the kind's keys in its branch, `Nothing` for a layout with no kinds, and the names `EnumeratedValue`, `PresenceField`, `ValueField`, `NumberField`.

## Options considered

| Criterion | Every key on every field, optional | The kind chooses a branch holding its keys |
|---|---|---|
| A `presence` field without `slots` | Read | Fails |
| A `state` on a field that is not `value` | Read | Fails |
| Types | One field type | A branch type for each kind that has keys (three) |
