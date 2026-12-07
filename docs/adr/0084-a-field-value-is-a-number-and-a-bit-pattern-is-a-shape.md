# 0084. A field value is a number, and a bit pattern is a shape

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (the codes left in step 2)

## Context

One type, `BitString`, read both a shape of bits and a code. A shape mixes fixed bits, `_` and letters: a layout's `pattern`, an instruction form's or EA variant's `encoding`, the page table's `linear_address`. A code is one field's value: an encoding's code (0079) was a quoted string of 0 and 1, such as `"0101"`. Other values that go into a field were `Integer`: event class values and selectors, CPUID classes, leaves and indices, frame type codes, descriptor selectors, a layout field's enumerated values, CPUID number fields' values, an immediate's `allowed` and fixed `value`, FP float constants, a presence field's `initial`. `Integer` also read quantities: `bytes`, `align`, `bits`, `compact_bits` and the like.

Whether a field's bits are read as a number or as a code depends on the field, not on where the field is: an immediate (`kind: immediate`) and a condition code (`kind: table`) both sit in instruction bits, and a register's number is a code with arithmetic (`encoding_base` plus n). A quoted `"0101"` can be misread as the octal number 65.

## Decision

- `BitString` is renamed `BitPattern`. It reads a shape: 0, 1, `_` and letters.
- `FieldValue` is a value of one field. It reads a plain decimal, `0x` or `0b` number, as `Integer` does, and fails on a quoted string. The field it goes into gives its width and its meaning; the last stage of step 3 checks that it fits.
- `Integer` stays for quantities that go into no declared field.
- These places take `FieldValue`:
  - the encodings of 0079: tables, registers' `encoding` and `encoding_base`, control registers' `encoding`;
  - event class `value` and event `selector`; CPUID class `value`, `leaf` and index `indices` (`Set<FieldValue>`); frame type `code`; page table descriptor `selector`;
  - a layout field's enumerated `value`; a CPUID number field's `allowed` and `value`; an immediate field's `allowed` and a fixed `value`;
  - FP float constant `value`, `s` and `d`; a presence field's `initial`.
- Numbers in the ELF data (`machine` value, relocation and DWARF `number`, property `type`, header `flags`) and the trigger `bank` stay `Integer`: no field of theirs is declared.
- How a value is written depends on its kind:
  - a code that goes into instruction bits is binary with as many digits as its field: `0b0101`;
  - a code outside the instructions that the documents print in hexadecimal is hexadecimal: event class and selector, CPUID class (`0x00000002`);
  - a number is decimal, or hexadecimal where it is already: CPUID leaf and index, frame type code, descriptor selector, immediates.
- The 96 quoted codes in 85 encoding lines are rewritten in binary, and the three CPUID class values in hexadecimal. No other value changes.

Decided by the user: `BitString` renamed `BitPattern` ("BitPattern으로 해놓고"); the size encodings, and so every encoding, are values ("사이즈 인코딩도 값으로 두는 게 맞겠다"); a type apart from `Integer` ("Integer랑은 구분해야 하지 않을까"); no quoted bit strings, since `"0101"` reads as octal 65 ("8진수 65라고 오해할 수 있으니까"); the notation by kind ("종류별로 ㄱㄱ"), after the immediates showed that where a value sits does not tell its kind ("필드로 들어가는 즉시값들도 비트가 되는데").

The builder's calls: the name `FieldValue`; the list of places; ELF numbers and the trigger bank left `Integer`; the three CPUID class values in hexadecimal, as the CPUID chapter writes them; the shared reading of `Integer` and `FieldValue`.

## Options considered

Which values are codes and which are numbers:

| Criterion | By where the value sits (instruction bits or not) | By the field that takes it |
|---|---|---|
| Immediates in instruction bits | Codes, though they are numbers | Numbers (`kind: immediate`) |
| Register numbers | Codes, though `encoding_base` adds n | The field's kind decides |
| Types | Codes `BitPattern`, numbers `Integer` | One, `FieldValue` |

How a field value is read:

| Criterion | `Integer` also reads a quoted 0/1 string | A new type for both notations | A new type for numbers only |
|---|---|---|---|
| `bytes: "0101"` | Reads as 5 | Fails | Fails |
| A code too short for its field | Passes if it fits | Fails on length | Passes if it fits |
| `"0101"` misread as octal | Possible | Possible | Cannot be written |

How a value is written (precedents read on 2026-12-07):

| Criterion | All decimal | By kind |
|---|---|---|
| Codes in instruction bits | `5` for `0101` | `0b0101`, as sail-riscv (`BEQ <-> 0b000`), LLVM TableGen (`BranchCC_rri<0b000, "beq">`) and Intel XED (`REG[0b000]`) |
| Codes outside the instructions | `32` for selector `0x20` | `0x20`, as riscv-opcodes `causes.csv` and `csrs.csv` and riscv-unified-db (`address: 0x300`) |
| Precedent | riscv-opcodes, in part (`14..12=0`, beside `6..2=0x18`) | The others above |
| Data changed | Every hexadecimal value | The quoted codes |

## Consequences

- The real data reads with these types.
- Where each number code gets its width (event, CPUID, frame type, descriptor) is in 0085.
