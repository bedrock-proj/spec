# Architecture Decision Records

Each decision about the declaration YAML and the engine that reads it, with its reasons and the options considered. 0001 says how these records are kept.

| Number | Title | Status |
|---|---|---|
| 0001 | [Record decisions in ADRs](0001-record-decisions-in-adrs.md) | Accepted |
| 0002 | [D1: An instruction form has one encoding](0002-d1-instruction-form-has-one-encoding.md) | Accepted |
| 0003 | [D2: `width: size` follows the form's size operand](0003-d2-size-width-follows-size-operand.md) | Accepted |
| 0004 | [D3: `variants[].bytes` sets the byte count of the payload item of the same key](0004-d3-variant-bytes-size-payload.md) | Accepted |
| 0005 | [D4: A payload item carries its byte count](0005-d4-payload-carries-its-byte-count.md) | Accepted |
| 0007 | [D6: A form whose encoding is not decided is `tbd: true`](0007-d6-unencoded-forms-are-tbd.md) | Accepted |
| 0008 | [D7: The instruction's root `operands` define every operand](0008-d7-root-operands-define-every-operand.md) | Accepted |
| 0009 | [D8: `fixed` and `payload` are lists of items with `operand`](0009-d8-fixed-and-payload-are-operand-lists.md) | Accepted |
| 0010 | [D9: `computed` in `repcc_observes` is a reserved word](0010-d9-computed-is-a-reserved-word.md) | Accepted |
| 0011 | [D10: Flag names are fields of the register the module names for them](0011-d10-flag-names-come-from-the-role-register.md) | Accepted |
| 0012 | [D11: An instruction alias names the operand it fixes](0012-d11-instruction-aliases-fix-a-table-operand.md) | Accepted |
| 0013 | [D12: The place that points at a field by its letter keeps the letter](0013-d12-letter-references-stay-letters.md) | Accepted |
| 0014 | [D13: An unnamed register slot takes its register's name](0014-d13-register-slots-take-register-names.md) | Accepted |
| 0015 | [D14: A page table descriptor marks its fields' roles with `kind`](0015-d14-descriptor-field-roles-are-kinds.md) | Accepted |
| 0016 | [D15: Helper C types stay strings and resolve by name](0016-d15-helper-c-types-resolve-by-name.md) | Accepted |
| 0017 | [D16: Assembly statements have an assembly code type](0017-d16-assembly-code-type.md) | Accepted |
| 0018 | [D17: plt forms are a list with a property-bit selector](0018-d17-plt-forms-list-collection.md) | Accepted |
| 0019 | [D18: One sentence describes every `size` operand](0019-d18-one-size-operand-description.md) | Accepted |
| 0020 | [D19: An extension lists the extensions it depends on](0020-d19-extensions-declare-depends.md) | Accepted |
| 0021 | [D20: No collection directories between items](0021-d20-no-collection-directories-between-items.md) | Accepted |
| 0022 | [D21: `unavailable` marks an operation a memory order cannot do](0022-d21-unavailable-memory-order-word.md) | Accepted |
| 0023 | [D22: The page table writes the linear address once](0023-d22-one-linear-address-layout.md) | Accepted |
| 0024 | [D23: `max_align_t` returns INDIRECT](0024-d23-max-align-t-return-class.md) | Accepted |
| 0025 | [D24: `allowed` names table entries](0025-d24-allowed-names-table-entries.md) | Accepted |
| 0026 | [D25: A table field takes only values in its table](0026-d25-table-fields-take-only-table-values.md) | Accepted |
| 0027 | [D26: Accuracy contract values are LaTeX math](0027-d26-accuracy-contract-latex.md) | Accepted |
| 0028 | [EA variants encode every field of their form; `EXT` is split](0028-ea-variants-encode-every-field.md) | Accepted |
| 0029 | [Every root operand is used](0029-every-root-operand-is-used.md) | Accepted |
| 0030 | [Layout and EA form letters and names do not repeat](0030-layout-and-ea-letters-and-names-do-not-repeat.md) | Accepted |
| 0031 | [Names in a list collection do not repeat](0031-list-collection-names-do-not-repeat.md) | Accepted |
| 0032 | [Step 2 reads D6, D11 and the form letters strictly](0032-step-2-reads-d6-d11-and-form-letters-strictly.md) | Accepted |
| 0033 | [References carry a `!ref` tag](0033-references-carry-a-ref-tag.md) | Accepted |
| 0036 | [Layout fields: the linear address field is its own record](0036-layout-field-records.md) | Accepted |
| 0037 | [Extensions own their words and keys](0037-extensions-own-their-words-and-keys.md) | Accepted |
| 0038 | [A key chooses a branch](0038-a-key-chooses-a-branch.md) | Accepted |
| 0039 | [Declarations are strict](0039-declarations-are-strict.md) | Accepted |
| 0040 | [Step 2 checks a file and the names inside it](0040-step-2-checks-one-file-and-its-names.md) | Accepted |
| 0041 | [A same-file check fails at its place](0041-a-failure-is-at-its-place.md) | Accepted |
| 0042 | [A declaration is the AST of one file](0042-a-declaration-is-one-files-ast.md) | Accepted |
| 0043 | [The node tree joins the modules and checks what crosses files](0043-the-node-tree.md) | Accepted |
| 0044 | [The engine is Rust, with crates beside the data](0044-the-engine-is-rust-with-crates-beside-the-data.md) | Accepted |
| 0045 | [YAML is read by saphyr and `FromYaml`](0045-yaml-is-read-by-saphyr-and-fromyaml.md) | Accepted |
| 0046 | [References know their kind and keep their target](0046-references-know-their-kind-and-keep-their-target.md) | Accepted |
| 0047 | [Extensions widen places with open declarations](0047-extensions-widen-places-with-open-declarations.md) | Accepted |
| 0048 | [One walk joins additions](0048-one-walk-joins-additions.md) | Accepted |
| 0049 | [Nodes are stored per kind](0049-nodes-are-stored-per-kind.md) | Accepted |
| 0050 | [Failures use thiserror and miette](0050-failures-use-thiserror-and-miette.md) | Accepted |
| 0051 | [Types and names](0051-types-and-names.md) | Accepted |
| 0052 | [Method names](0052-method-names.md) | Accepted |
| 0053 | [No identifier becomes a string](0053-no-identifier-becomes-a-string.md) | Accepted |
| 0054 | [Word means only the size W](0054-word-means-only-the-size-w.md) | Accepted |
| 0055 | [The framings are invariants](0055-the-framings-are-invariants.md) | Accepted |
| 0056 | [Stack records, state records and the event frame are records](0056-stack-records-state-records-and-the-event-frame-are-records.md) | Accepted |
| 0057 | [A control register is a register](0057-a-control-register-is-a-register.md) | Accepted |
| 0058 | [A table encodes its entries in named fields](0058-a-table-encodes-its-entries-in-named-fields.md) | Accepted |
| 0059 | [Form fields are keyed by their letter](0059-form-fields-are-keyed-by-their-letter.md) | Accepted |
| 0060 | [An operand's role is apart from its encoding](0060-an-operand-s-role-is-apart-from-its-encoding.md) | Accepted |
| 0061 | [A reference may be relative to a base its place names](0061-a-reference-may-be-relative-to-a-base-its-place-names.md) | Accepted |
| 0062 | [A form item's kind chooses its record](0062-a-form-item-s-kind-chooses-its-record.md) | Accepted |
| 0063 | [A map's keys name what exists](0063-a-map-s-keys-name-what-exists.md) | Accepted |
| 0064 | [Text with placeholders is format text](0064-text-with-placeholders-is-format-text.md) | Accepted |
| 0065 | [An autoupdate writes only its direction](0065-an-autoupdate-writes-only-its-direction.md) | Accepted |
| 0066 | [A gather or scatter address is written in its syntax](0066-a-gather-or-scatter-address-is-written-in-its-syntax.md) | Accepted |
| 0067 | [A size the encoding selects is a table field](0067-a-size-the-encoding-selects-is-a-table-field.md) | Accepted |
| 0068 | [An implementation-given register width is a word](0068-an-implementation-given-register-width-is-a-word.md) | Accepted |
| 0069 | [An accuracy contract has no notation](0069-an-accuracy-contract-has-no-notation.md) | Accepted |
| 0070 | [An anchor's results are keyed by operand](0070-an-anchor-s-results-are-keyed-by-operand.md) | Accepted |
| 0071 | [An extension adds to any collection with an addition](0071-an-extension-adds-to-any-collection-with-an-addition.md) | Accepted |
| 0072 | [A register names a shared format with `format`](0072-a-register-names-a-shared-format-with-format.md) | Accepted |
| 0073 | [A layout field's kind chooses its keys](0073-a-layout-field-s-kind-chooses-its-keys.md) | Accepted |
| 0074 | [A table field gives a payload's length](0074-a-table-field-gives-a-payload-s-length.md) | Accepted |
| 0075 | [A set is an item, a range or a list of sets](0075-a-set-is-an-item-a-range-or-a-list-of-sets.md) | Accepted |
| 0076 | [A declaration type is written once, and a referable one holds its value or a reference](0076-a-declaration-type-is-written-once-and-a-referable-one-holds-its-value-or-a-reference.md) | Accepted |
| 0077 | [An enum's variants say what chooses them](0077-an-enum-s-variants-say-what-chooses-them.md) | Accepted |
| 0078 | [The ABI declarations](0078-the-abi-declarations.md) | Accepted |
| 0079 | [An encoding's codes are values of declared fields](0079-an-encoding-s-codes-are-values-of-declared-fields.md) | Accepted |
| 0080 | [A directory collection's names may be under a key](0080-a-directory-collection-s-names-may-be-under-a-key.md) | Accepted |
| 0081 | [The engine reads the YAML, and LaTeX reads the TeX files](0081-the-engine-reads-yaml-and-latex-reads-the-tex-files.md) | Accepted |
| 0082 | [The memory tables and the data formats have directories of their own](0082-memory-tables-and-data-formats-have-directories-of-their-own.md) | Accepted |
| 0083 | [A data format is the shape of a value that moves between places](0083-a-data-format-is-the-shape-of-a-value-that-moves-between-places.md) | Accepted |
| 0084 | [A field value is a number, and a bit pattern is a shape](0084-a-field-value-is-a-number-and-a-bit-pattern-is-a-shape.md) | Accepted |
| 0085 | [A list names the field its items' codes go into](0085-a-list-names-the-field-its-items-codes-go-into.md) | Accepted |
| 0086 | [The place names every child file](0086-the-place-names-every-child-file.md) | Accepted |
| 0087 | [The node code has the shape of the declaration code](0087-the-node-code-has-the-shape-of-the-declaration-code.md) | Accepted |
| 0088 | [Generated walks build the nodes and resolve the references](0088-generated-walks-build-the-nodes-and-resolve-the-references.md) | Accepted |
| 0089 | [A reference's `Id` indexes its target type's `Paths`](0089-a-reference-s-id-indexes-its-target-type-s-paths.md) | Accepted |
| 0090 | [A node resolves the names it holds; a name under a base is found in the base's node](0090-a-node-resolves-the-names-it-holds-and-a-name-under-a-base-is-found-in-the-base-s-node.md) | Accepted |
| 0091 | [Every declaration keeps the place it was read at](0091-every-declaration-keeps-the-place-it-was-read-at.md) | Accepted |
| 0092 | [Every module's declarations at one path are one declaration](0092-every-module-s-declarations-at-one-path-are-one-declaration.md) | Accepted |
