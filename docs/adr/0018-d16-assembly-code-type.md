# 0018. D16: Assembly statements have an assembly code type

Status: Accepted
Date: 2026-12-06
Source: Inventory D16; conversation of 2026-12-06 (session 828cb3c3, messages 688–821)

## Context

got, tlsdesc and plt hold assembly statements as strings ("MOV.Q [PC + symbol@gotpcrel32s], R0"). Each holds instruction names (MOV, LEA, CALL, JMP, CFILAND, all real instructions), register names (PC, R0) and relocation notations (`@gotpcrel64`, the `notation` of `elf/relocations/*/relocation.yaml`). plt's `padding: "NOP"` is an instruction name alone.

## Decision

The assembly statements (got `relaxations` `original` and `relaxed`, 8; tlsdesc `sequences` `descriptor`, `relaxed` and `call.assembly`, 6; the instructions of plt `forms`, 3; plt `padding`, 1) have an assembly code type, not text. For now the loader keeps the string and does not resolve the instructions, registers or notations in it. An instruction's `syntax` is a template with operand placeholders and is not this type.

Decided by the user. The user first chose text (option 1), then said that anything written as an assembly instruction should not stay a string but be an assembly code type that does nothing for now; `padding` the same (option 1 of the padding question).

## Options considered

The statements:

| Criterion | 1. Text | 2. Check only the `@notation` | 3. Parse and check everything |
|---|---|---|---|
| YAML | None | None | None |
| Loader | Keeps the string | Finds `@name` and joins it to a relocation's `notation` | Parses with the instructions' `syntax` grammar and joins instructions, size suffixes, registers and notations |
| Added to the loader | Nothing | A regular expression | An assembly parser; the loader does the work of whatever reads `syntax` |
| Typos caught | None | ELF's own relocation names | All |
| Loaded shape | A string | A string and its relocation references | Instruction and operand structure |

`padding: "NOP"`:

| Criterion | 1. Assembly code | 2. The schema finds the instruction | 3. A path in the YAML |
|---|---|---|---|
| YAML | None | None | `padding: isa/instructions/NOP` |
| Schema | The same type as the `forms` instructions | "A name in `isa/instructions`"; a data path in the engine | An ordinary reference |
| Loaded shape | A string | Joined to the NOP instruction | As 2 |
| Matches the `forms` instructions | Yes | No: `"CFILAND"` in `forms` stays a string | As 2 |
| Freeze | Kept | Kept | plt is already reopened by D17 |

## Consequences

- The engine has one shared assembly string type (`bedrock.declaration.assembly_string`).
