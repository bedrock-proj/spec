# 0064. Text with placeholders is format text

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

An instruction form's `syntax` is text with `{name}` placeholders (`"AND.{size} {src}, {dst}"`); each placeholder names an operand, looked up in the form and then in the root `operands` (0059). It is a template, not assembly code (0017). An array register's name is written the same way: the group's list file has `R{n}`, the register's directory is `R{n}`, and the register's `array` defines `n` (`{n: {start: 0, end: 15}}`); five groups have one (R, GS, F, P, V). The name was a key of the group's directory collection, a string. The `description` of an array register also wrote `{n}` ("General-purpose register {n}."); it is LaTeX text, whose braces group (`$64 \times 2^{n}$` in a cpuid description), and the deleted engine printed it as $n$ in one row for the whole array. The text never defines `n`; the group's description gives the range ("General-purpose registers R0 through R15."), and the other registers of a group are described by a noun alone ("Stack segment.").

## Decision

- Text with `{name}` placeholders is format text, `value::text::Format<Item>`: a list of parts, each literal text or a placeholder. `Item` is the type of what a placeholder names (a reference is a value).
- An instruction form's `syntax` is `Format<Operand>`.
- A directory collection takes the type of its keys, `Directory<Item, Key = Name>`, `Name` being the item directory's name (0076). A register group's registers are `Directory<Register, Format<Range<Integer>>>`: a placeholder in a register's name names an entry of that register's `array`.
- An array register's `description` names the register without its variable ("General-purpose register.") and stays LaTeX text. The YAML was reopened for these five lines; no sentence was added.

Decided by the user: one format text type for `syntax` and for `R{n}` ("FormatText로 하면 안 되나 마찬가지로 R{n} 돼있는 거에도 쓸 수 있음", "FormatText ㄱㄱ"); the variable dropped from the descriptions ("그냥 $n$ 없애는 것도", "빼기 ㄱㄱ"). The builder's calls: the type of a placeholder as a parameter, and the directory collection's key parameter.

## Options considered

| Criterion | Text, checked separately | `Template<Operand>` for `syntax` only | `Format<Item>` for `syntax` and register names |
|---|---|---|---|
| A placeholder's type | Hidden in a string | `Operand` | `Operand`; `Range<Integer>` for an array register |
| Where placeholders are checked | Step 3 scans the string again | Step 2, by the scopes of 0059 | Step 2, by the scope of the place |
| Array register names | Strings | Strings | Format text |
| New types | None | `Template<Item>` | `Format<Item>`, and a key parameter on the directory collection |

An array register's `description`:

| Criterion | No variable | `$n$` | LaTeX format text | Unchanged `{n}` |
|---|---|---|---|---|
| YAML | Five lines | Five lines | None | None |
| Meaning | The whole array, as the group's other registers | The whole array, `n` a math variable never defined in the text | One description for each register | Reads as a placeholder but is a LaTeX group |
| New types | None | None | A format text with LaTeX parts | None |
| Ambiguity | None | None | A rule to tell a placeholder from a LaTeX group | What is read differs from what it means |

## Consequences

- No engine rule turns `{n}` in a description into math.
