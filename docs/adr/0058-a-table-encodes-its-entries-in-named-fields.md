# 0058. A table encodes its entries in named fields

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

`isa/size.yaml` held the sizes in `sizes` and their encodings in `sets`, a map from a set name such as `SIZE_BWLQ` to a map from size to code. FP's `size.yaml` had the same shape. `isa/condition_code.yaml`, `isa/memory_order.yaml` and FP's `float_condition.yaml` held a list of entries, each with a `value`. The root of each file was only the file that held the entries, so its type had no name. A size set and a condition code table are encodings, but neither gave the width of the field that holds the code. An instruction or EA form field with `kind: size` or `kind: table` names its table with `table:`; D24 and D25 call what a table holds its entries.

## Decision

- Each of these files is a table, `Table<Item>`: `fields` and `table`.
  - `fields` is a list collection of the table's fields, each with `bits`. A field is `Field<Item>`, a field of the table of `Item`s, so an entry's `encoding` keys are fields of its own table.
  - `table` is a list collection of the entries. Each entry has `encoding`, a map from a field name to its code in that field, a value that fits in the field's `bits` (0079, 0084).
- The sizes keep their set names as field names: `SIZE_BWLQ` 2 bits, `SIZE_LQ` 1, `SIZE_BW` 1; FP `SIZE_SD` 1, `SIZE_HSD` 2, `SIZE_TZZ_HSD` 3.
- The condition code, memory order and float condition tables have one field each, named after the operand that takes it: `cc` 4 bits, `order` 3 bits, FP `cc` 4 bits.
- A field's `table` names a field of a table: `isa/size#SIZE_BWLQ`, `isa/condition_code#cc`, `isa/memory/memory_order#order`, `isa/extensions/FP/float_condition#cc`. The 42 places that named the condition code, memory order and float condition tables now name their field.
- Each table keeps its file: `size.yaml`, `condition_code.yaml`, `memory_order.yaml` (in `isa/memory/`, 0082), `float_condition.yaml`. The module root's field that holds the table names it (`#[child(directory = ".", part = "size")]`), as it names every other part. The entry type names no file, so `dyn Entry` is a type (0077).
- The YAML was reopened for these changes; no sentence was added. The names of the entries are unchanged, and every reference to a size or to a size set is unchanged.

Decided by the user: the root of a table file is a table ("B로 가면"); `fields` with a name and `bits`, and `table` with the entries' codes as a map ("fields: 해서 필드 이름 … bits: 2 … table[].value: MapCollection<Integer>"); `encoding` in place of `value` ("encoding으로 바꾸고"); the operand names as the single field names ("각각 이름 있잖아 cc랑 order"); one shape for every table, each table keeping its file ("a 랑 i ㄱㄱ"); no file name on the entry type ("그대로 냅둬"). The builder named the trait `Entry` after D24's table entries.

## Options considered

The root of a file that holds the entries:

| Criterion | A. Not a type: the file is the collection | B. A table |
|---|---|---|
| Name of the root type | None needed | `Table`, after `kind: table`, `table:` and D24/D25 |
| Place for the field width | None | `bits` of a field |
| Size sets | No place in the root; moved to another file | Kept in the table |

How the size table is written:

| Criterion | Sizes in one file, each set a table file in a directory of its own | `fields` and `table` in one file, each entry's codes in `encoding` |
|---|---|---|
| References changed | 584 size set references | None |
| Files | `size.yaml` splits into a size list and a directory per set | `size.yaml` stays |
| Entry shape | A set maps sizes to codes; a condition defines itself | Every entry defines itself and carries its codes |

The condition code, memory order and float condition tables (the user chose a):

| Criterion | a. The same shape as the size table | b. A root `bits` and a single `encoding` |
|---|---|---|
| References changed | 42 now name the field | None |
| Types | One `Table<Item>` | Two root shapes and two `encoding` shapes |
| A field's `table` | Always names a field | Names a field for sizes, a whole table otherwise |

The file name of a table (the user chose i):

| Criterion | i. Each table keeps its file | ii. `table.yaml` in a directory at the same path |
|---|---|---|
| Files moved | None | Six |
| References and TeX | Unchanged | Unchanged |

## Consequences

- Step 2 checks that each key of an entry's `encoding` is a name in `fields`, as it checked the size sets against `sizes`.
- Step 3 checks that the `table` of a field names a table field, and that `allowed`, `excluded` and an alias `value` name entries that have a code in that field.
