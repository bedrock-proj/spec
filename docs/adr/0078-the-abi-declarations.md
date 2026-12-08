# 0078. The ABI declarations

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (the ELF and C ABI crates under `#[declaration]`)

## Context

The ELF ABI has 85 YAML files under `elf`: 69 relocations, 5 code models, their two list files, and one each of `dwarf`, `got`, `header`, `plt`, `properties`, `section_flags`, `tcb`, `tls` and `tlsdesc`. The C ABI has 58 under `c/abi`: 50 helpers, their list file, and one each of `atomics`, `call_relocation`, `memory_order`, `registers/preservation`, `registers/return`, `stack` and `types`. Their places are in the inventory's ELF ABI and C ABI tables.

They refer to ISA declarations of more than one module: a relocation's places name the base's `CALL` and CFI's `PCALL`; the register sets name the base's general registers and FP's and VECTOR's registers; a property bit names extensions. The ISA's instructions and EA forms are generic over what an extension adds (0047), so FP's instruction is another type than the base's; its registers, register groups, extensions and memory orders are one type each (0011).

## Decision

- Each ABI has a crate of declarations beside its data, `bedrock_elf` in `elf/engine` and `bedrock_c_abi` in `c/abi/engine` (0044), with a root record of its child files, `Root`, read with `Context::read_root` (0045).
- A place that takes an instruction or an EA form of any module holds `Reference<dyn AnyInstruction>` or `Reference<dyn AnyForm>` (0077). A place that takes an ISA register, extension, size or memory order, or an ELF relocation, holds a reference to it (`Reference<Register>`, `Set<Reference<Register>>`, `Reference<Extension>`, `Reference<Size>`, `Reference<MemoryOrder>`, `Reference<Relocation>`): an ABI file points at the declarations of the ISA and of the ELF ABI and never declares one there (0076). The places: ELF dwarf `return_address` and a number's `registers`, properties `data`, a bit's `extension`; C ABI preservation `preserved` and `volatile`, return `sret_address` and a class's `registers`, a memory order's `instruction_order`, and the five `call_relocation` forms.
- The types follow the inventory's places:
  - **Relocation:** `bits` is an integer or the word `uleb128` or `variable`; `overflow` the word `check` or `wrap`; `notation` a name, the one the relocation gives itself; `calculation` text. A place is the word `data` or `relocation`, or a record of an EA form, an operand word (`displacement`, `immediate`), an instruction and a set of instructions.
  - **Header:** the machine's `name` is a name it defines; `EI_CLASS`, `EI_DATA` and each `EI_OSABI` are words of the ELF standard, with all of the standard's values (`ELFCLASSNONE`, `ELFCLASS32`, `ELFCLASS64`; `ELFDATANONE`, `ELFDATA2LSB`, `ELFDATA2MSB`; the 17 `ELFOSABI_` values from `NONE` to `OPENVOS`).
  - **Properties:** a property's `type` is its number; `merge` a word; `bits` a list collection of bits, each with `bit`, a description and an extension; `bits_of` the property whose bits it shares, held through a `Box` (0077); `values` enumerated values.
  - **Got, tcb, tlsdesc:** each has a `Slot` type of its own.
  - **Assembly statements:** `value::text::Assembly` (0017).
  - **Dwarf:** a number is a record of `number` and the optional `registers`, `column`, `control_registers` and `vendor_numbers`.
  - **Helper:** `returns` and `parameters` are names under `c/abi/types` (0016); `operator` a word of 16.
  - **Memory order:** `load` and `store` are the word `unavailable` or an ordered list of steps, each the word `access` or an instruction.
  - **Types:** a type's `return_class` is a class of `registers/return`.

Decided by the user: the ABI crates beside their data (0044); the places of the inventory; a place that takes any of several types holds a reference to a trait they implement (0077); one register type for every module (0011); "진행" for these crates; the places that take an ISA register, extension or size take only a reference ("8곳을 Reference<T>로", 2026-12-08), and so do those that take an ISA memory order or an ELF relocation ("Reference<T>로", 2026-12-08).

The builder's calls: the root name `Root`; the traits `AnyInstruction` and `AnyForm`; a word enum holding all of the ELF standard's values, not only those in the data; `notation` and the machine's `name` as names; one `Slot` type for each table; a relocation place and a dwarf number as records with optional keys, as the inventory writes them; `calculation` as text; the property `type` field named `number`.

## Options considered

What the ABI places that take a declaration of the ISA or of the ELF ABI hold (the user chose the reference, 2026-12-08):

| Criterion | `Reference<T>` | `T`, a value or a reference |
|---|---|---|
| A value written there | Fails reading | Read, and builds no node or member; nothing reports it |
| The ABI trees' builders | Nothing for ISA or ELF types | An empty `Build` for the ISA types whose value holds children (register, extension, size); none for a memory order or a relocation |
| YAML | Unchanged: every one is a `!ref` or a name under a `collection` | Unchanged |

| Criterion | One `Slot` type for each of got, tcb and tlsdesc | One `Slot` shared by the three |
|---|---|---|
| What it says | A GOT slot, a TCB slot and a TLS descriptor slot are different things | The three are one thing |
| Types | Three of the same shape | One |
| Rule | Kept: no type just because fields repeat | Broken |

| Criterion | A word enum of the standard's values | A word enum of the values in the data | A name |
|---|---|---|---|
| A value the data does not use yet | Read | Fails | Read |
| A word not in the standard | Fails | Fails | Read |

## Consequences

- A test that reads the real data reads the `elf` and `c/abi` roots with no failures: 69 relocations, 50 helpers, 26 C types.
- Pass 2 checks that a reference in a `dyn` place reaches a type that implements the trait.
- The ABI crates' nodes are designed later; until then their crates depend on `bedrock_isa` only for what their declarations name.
