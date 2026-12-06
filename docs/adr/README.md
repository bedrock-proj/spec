# Architecture Decision Records

Each decision about the declaration YAML and the engine that reads it, with its reasons and the options considered. 0001 says how these records are kept.

| Number | Title | Status |
|---|---|---|
| 0001 | [Record decisions in ADRs](0001-record-decisions-in-adrs.md) | Accepted |
| 0003 | [D1: An instruction form has one encoding](0003-d1-instruction-form-has-one-encoding.md) | Accepted |
| 0004 | [D2: `width: size` follows the form's size operand](0004-d2-size-width-follows-size-operand.md) | Accepted |
| 0005 | [D3: `variants[].bytes` sets the byte count of the payload item of the same key](0005-d3-variant-bytes-size-payload.md) | Accepted |
| 0006 | [D4: A payload item carries its byte count](0006-d4-payload-carries-its-byte-count.md) | Accepted |
| 0007 | [D5: Encoding fields are written as layout field lists](0007-d5-encoding-fields-are-layout-field-lists.md) | Accepted |
| 0008 | [D6: A form whose encoding is not decided is `tbd: true`](0008-d6-unencoded-forms-are-tbd.md) | Accepted |
| 0009 | [D7: The instruction's root `operands` define every operand](0009-d7-root-operands-define-every-operand.md) | Accepted |
| 0010 | [D8: `fixed` and `payload` are lists of items with `operand`](0010-d8-fixed-and-payload-are-operand-lists.md) | Accepted |
| 0011 | [D9: `computed` in `repcc_observes` is a reserved word](0011-d9-computed-is-a-reserved-word.md) | Accepted |
| 0012 | [D10: Flag names are fields of the register with that role](0012-d10-flag-names-come-from-the-role-register.md) | Accepted |
| 0013 | [D11: An instruction alias names the operand it fixes](0013-d11-instruction-aliases-fix-a-table-operand.md) | Accepted |
| 0014 | [D12: Places that point at a field by its letter keep the letter](0014-d12-letter-references-stay-letters.md) | Accepted |
| 0015 | [D13: An unnamed register slot takes its register's name](0015-d13-register-slots-take-register-names.md) | Accepted |
| 0016 | [D14: A page table descriptor's names resolve in its own layout](0016-d14-descriptor-names-resolve-in-its-layout.md) | Accepted |
| 0017 | [D15: Helper C types stay strings and resolve by name](0017-d15-helper-c-types-resolve-by-name.md) | Accepted |
| 0018 | [D16: Assembly statements have an assembly code type](0018-d16-assembly-code-type.md) | Accepted |
| 0019 | [D17: plt forms are a list with a property-bit selector](0019-d17-plt-forms-list-collection.md) | Accepted |
| 0020 | [D18: One sentence describes every `size` operand](0020-d18-one-size-operand-description.md) | Accepted |
| 0021 | [D19: An extension lists the extensions it depends on](0021-d19-extensions-declare-depends.md) | Accepted |
| 0022 | [D20: No collection directories between items](0022-d20-no-collection-directories-between-items.md) | Accepted |
| 0023 | [D21: `unavailable` marks an operation a memory order cannot do](0023-d21-unavailable-memory-order-word.md) | Accepted |
| 0024 | [D22: The page table writes the linear address once](0024-d22-one-linear-address-layout.md) | Accepted |
| 0025 | [D23: `max_align_t` returns INDIRECT](0025-d23-max-align-t-return-class.md) | Accepted |
| 0026 | [D24: `allowed` names table entries](0026-d24-allowed-names-table-entries.md) | Accepted |
| 0027 | [D25: A table field takes only values in its table](0027-d25-table-fields-take-only-table-values.md) | Accepted |
| 0028 | [D26: Accuracy contract values are LaTeX math](0028-d26-accuracy-contract-latex.md) | Accepted |
| 0029 | [Declarations are strict, frozen pydantic models](0029-strict-pydantic-declarations.md) | Accepted |
| 0030 | [The engine code sits beside the data it reads](0030-engine-beside-its-data.md) | Accepted |
| 0031 | [The import contract code is in its own `tools/` root](0031-import-contracts-in-tools-root.md) | Accepted |
| 0032 | [Engine types follow the schema inventory one to one](0032-types-follow-the-schema-inventory.md) | Accepted |
| 0033 | [Extensions close open frames, only where they widen a place](0033-extensions-close-open-frames.md) | Accepted |
| 0034 | [Fragment files have fragment types](0034-fragment-types.md) | Accepted |
| 0035 | [Loading a file checks it and the names inside it](0035-load-one-file-and-its-names.md) | Accepted |
| 0037 | [One `KeyDiscriminator` chooses a branch by its key](0037-key-discriminator.md) | Accepted |
| 0038 | [The C ABI memory order types are named for C lowering](0038-c-abi-memory-order-type-names.md) | Accepted |
| 0039 | [VECTOR's fixed `address` and payload `displacement` move to VECTOR](0039-vector-kinds-in-vector.md) | Accepted |
| 0040 | [The YAML key `register` is the field `register_`](0040-register-key-alias.md) | Accepted |
| 0041 | [Layout fields: the linear address field is its own record](0041-layout-field-records.md) | Accepted |
| 0042 | [Same-file names are checked by their type and the validation context](0042-same-file-names-by-type-and-context.md) | Accepted |
| 0043 | [EA variants encode every field of their form; `EXT` is split](0043-ea-variants-encode-every-field.md) | Accepted |
| 0044 | [Every root operand is used, recorded in the validation context](0044-every-root-operand-is-used.md) | Accepted |
| 0045 | [Layout and EA form letters and names do not repeat](0045-layout-and-ea-letters-and-names-do-not-repeat.md) | Accepted |
| 0046 | [Names in a list collection do not repeat](0046-list-collection-names-do-not-repeat.md) | Accepted |
| 0047 | [The layout field type parameter has a Protocol bound and a default](0047-layout-field-parameter-bound-and-default.md) | Accepted |
| 0048 | [Declaration string types share one parent](0048-declaration-strings-share-one-parent.md) | Accepted |
| 0049 | [A union with an operand name chooses its branch with a discriminator](0049-operand-name-unions-choose-by-shape.md) | Accepted |
| 0050 | [Step 2 reads D6, D11 and the form letters strictly](0050-step-2-reads-d6-d11-and-form-letters-strictly.md) | Accepted |
| 0051 | [The `operands` key is a type that rejects `computed`](0051-the-operands-key-is-a-type-that-rejects-computed.md) | Accepted |
| 0052 | [One helper finds repeated items, on `collections.Counter`](0052-one-helper-finds-repeated-items.md) | Accepted |
| 0053 | [References carry a `!ref` tag](0053-references-carry-a-ref-tag.md) | Accepted |
| 0054 | [No identifier becomes a string, checked by a test in `tools/`](0054-no-identifier-becomes-a-string.md) | Accepted |
| 0055 | [Declarations hold their file and their children](0055-declarations-hold-their-file-and-children.md) | Accepted |
| 0056 | [A file's declaration holds the references written in its file](0056-a-file-declaration-holds-its-references.md) | Accepted |
| 0057 | [An extension's addition to a base item names it with `augments`](0057-augments-names-the-base-item.md) | Accepted |
| 0058 | [The node tree joins the modules and checks what crosses files](0058-the-node-tree-joins-the-modules-and-checks-across-files.md) | Accepted |
