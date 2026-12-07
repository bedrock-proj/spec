# 0066. A gather or scatter address is written in its syntax

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, VECTOR)

## Context

A `fixed` item names an operand that a form does not encode and fixes it: to a size, a register, a value or the next instruction (0060). VGATHER and VSCATTER had one more branch, used in their 18 forms: an `address` operand made of other operands of the form (`{operand: address, base: base, stride: stride}`, `{operand: address, index: index}`, with `scaled: true` and `displacement: disp` in some). These items fixed no value; they wrote how the address is built. No one key was in every such item, so no key chose the branch (0038), and the branch needed a type of its own in VECTOR and a `Fixed` parameter on the base's form and instruction (0047). Every form of each instruction had the same `syntax` (`"VGATHER.{size} {govern}, {completion}, {address}, {dst}"`). The section Gather and Scatter Addresses of the effective address chapter gives the offset of each element for each address form, `[base + stride]` through `[base + index * scale + disp]`.

## Decision

- A gather or scatter form writes its address in its `syntax`, as the section writes its address forms: `[{base} + {stride}]`, `[{index}]`, `[{base} + {index}]`, `[{base} + {index} * scale]`, `[{base} + {index} * scale + {disp}]`. The prose of that section gives what each address means.
- `fixed` has no address branch, and the operand `address` is gone from the two instructions. An overlap with it is an overlap with `index` (`[index, dst]`, 7 places in VGATHER).
- `fixed` is not a widened place: the base's form and instruction take no `Fixed` parameter.

Decided by the user: the address left to prose rather than a system of its own ("그냥 산문으로 설명하는 쪽으로"), with its form written in the syntax ("2: syntax에 모양").

## Options considered

| Criterion | Address branch of `fixed` | Only the `fixed` items removed | The address form in `syntax` |
|---|---|---|---|
| The form of each address | Data | Prose only | Data |
| Its meaning | Prose | Prose | Prose |
| Assembler and TableGen | Built from the branch | Cannot write the operand | `syntax` as it is |
| How the branch is chosen | No key is in every item; a new rule (several keys, or the branch left over) | None | None |
| Types | VECTOR `Fixed` and `AddressFixed`; a `Fixed` parameter on form and instruction | None | None |
| YAML | None | 18 `fixed` items | 18 `fixed` items, 18 `syntax` lines, 2 root operands, 7 overlaps |

## Consequences

- VECTOR widens no place of the base (0068).
- `scale` in a syntax is text, as in the section's table.
