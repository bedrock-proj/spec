# 0012. D11: An instruction alias names the operand it fixes

Status: Accepted
Date: 2026-12-06
Source: Inventory D11 and its application notes; conversation of 2026-12-06 (session 6e17efab, messages 1568–1574)

## Context

Only REPcc has `aliases`: `{name: REP, value: T}`, meaning REPcc with `cc` fixed to `T` of `isa/condition_code`. The YAML did not say which operand `T` is a value of, and descending from the instruction's root does not reach `T`. The form's `cc` field (`kind: table`, `table: isa/condition_code#cc`) already names a table entry in `excluded: [F]`.

## Decision

An alias is `{name, operand, value}`. `operand` points at the operand it fixes (D7); `value` is looked up in the `table` of that operand's field, as `excluded` is. Step 2 checks that the operand is a `kind: table` field. In the YAML, REPcc gets `operand: cc`.

Decided by the user (option 3).

## Options considered

| Criterion | 1. The schema holds the path | 2. Look in the `kind: table` field | 3. The YAML names the operand |
|---|---|---|---|
| YAML | None | None | One place: `{name: REP, operand: cc, value: T}` |
| Schema | "A name in `isa/condition_code`"; a data path in the engine | "A name in the `table` of the instruction's `kind: table` field", like `excluded` | "A name in the `table` of the field `operand` points at", like `excluded`, with D7's `operand:` |
| Checks | The path exists | Exactly one `kind: table` field | The operand is a `kind: table` field |
| What the alias fixes | Not in the YAML | Not in the YAML | In the YAML |
| Freeze | Kept | Kept | Reopens the root `aliases` |

## Consequences

- Applied to the YAML on 2026-12-06.
- Checking that the operand is a table field is a same-file check (0041); finding `value` in the table crosses files. Step 3 checks that an alias `value` is a name of the `table` of its operand's field.
