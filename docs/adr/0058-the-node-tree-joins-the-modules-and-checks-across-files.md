# 0058. The node tree joins the modules and checks what crosses files

Status: Accepted
Date: 2026-12-06
Source: Design "3단계: 노드 트리" (working document), decisions 1–6; conversations of 2026-12-06 and 2026-12-07 (sessions 4919038d and c7c8f8f5)

## Context

Step 2 reads each file into a declaration that holds its child files (0055) and the references written in it (0056), and checks only what one file can show (0035). What needs another file is step 3: resolving the 4,719 references, joining what each extension adds to a base item (0057), and the checks D10, D11, D13, D15 and D24. A declaration is the AST of one file; the node tree is a separate object tree made from those ASTs.

## Decision

The user decided:

- **Roots.** The tree has three roots, `isa`, `elf` and `c/abi`, named as a reference starts. There is no notion of chosen extensions: `isa/extensions/extension.yaml` lists every extension, the tree is always the whole specification, and a listed extension whose addition is not given is an error.
- **Path parts (B).** A file read in its parent's directory (`Child(".")`) is a path part named by a literal in its parent node's class (`size`, `frame`, `properties`, `return`, …). A list file is transparent: its items are children of the directory. No path part is made from a file name.
- **Members (M1).** A member (`#name`) is not a node. The node a reference's path reaches returns the record inside its declaration (a layout field, a size, a size set, an opcode space, a named value, a return class, a frame slot, a program property or bit).
- **Extensions (G1, P1, 2b, Y2).** What an extension owns is found only under its node, `isa/extensions/<X>/…`. What it adds to a base item (0057) is found only by the base item's path, and the group or class directory that adds is no node under the extension. Items are added after the base item's own in module order; a name the base item already has is an error. A layout fragment writes its letters on bits the base pattern leaves `_`. A node holds the base declaration and the fragment declarations, and a method gives the joined layout.
- **Module order.** Extensions are joined in `depends` order, and those of one rank in list order.
- **Entry points (T2, I1).** Each extension's package builds the node of what it adds, with a parent type the base defines, and the base entry point joins each to its list item by directory. There are three entry points, as the import contracts allow: `isa` takes the base declaration and the extension nodes, `elf` takes its declaration and the `isa` tree, `c/abi` takes its declaration and the `elf` tree. All take loaded declarations; the caller loads the nine starting points.
- **Nodes.** A node is a `dataclass(slots=True)` that changes while the tree is built and is frozen after: a join makes the joined base item as a new node and puts it in its parent's place, and then `SpecificationTree.freeze` makes every node of the specification refuse a change (`Node.freeze`, through `__setattr__`). The type of `declaration` is a type argument, `Node[DeclarationT]`, covariant so that a node of any kind is a `Node`: a mutable field cannot be narrowed in a subclass (pyright strict refuses it, and refuses a field over a read-only property too). The tree adds a root in place. A resolved target is never stored in a node.
- **References (5a, R1, V1, F3).** Node code resolves each reference with the kinds its place takes, checked with `isinstance`: `resolve(reference, kind) -> node`, overloaded for two or three kinds, and `resolve_member(reference, kind) -> record`. A field's `table` is a size set (a member) or a node of the base parent kind `FieldTableNode`, which `condition_code`, `memory_order` and FP's `float_condition` subclass, giving their entry names in order. Every reference a file's declaration holds must be resolved; one no code resolves is an error.
- **Frame fragment slots.** A slot of CFI's `event/frame.yaml` writes `augments` and its layout, and no `name`: the slot it adds to is the one `augments` names. The key was removed from the YAML and from `ProcessorEventFrameFragmentSlotDeclaration`, and the fragment's `slots` is a plain list, not a list collection.
- **Method names.** A value a node gives with no argument and no work is a property named by a noun (`children`, `files`, `references`, `entry_names`). Anything else is a method named by a verb (`find_child`, `find_member`, `look_up`, `resolve_node_reference`, `build_tree`, `add_root`, `expand`, `join_layout`, `check_flags`, …), or by `is_` for a question (`is_seen_from`). A method that gives a new node and leaves its own as it is, is named by a past participle (`augmented`). The builders keep `of`, as in step 2. A method returns one thing: `augmented` gives the joined node, and `check_repeated_names` the failures of names an augmentation repeats.
- **Errors (E2, O1).** Each stage collects every failure and raises before the next stage starts. A stage raises `SpecificationTreeError`, an `ExceptionGroup` of one `ValidationError` for each file, of `PydanticCustomError`s whose type is the failure's kind, with the file's path as a note, as `DeclarationLoadError` does.

Decided by the user.

The builder made these calls while the user slept, told to go on without questions, and they are listed here for the user's review:

- **Stating references.** A node states each reference it holds, with the kinds its place takes, as a `NodeReference` from its `references` property. `SpecificationTree.check_references` resolves all of them, so one stage reports every failure, and then reports `reference_unchecked` for each reference of a file a node holds that no node stated and no earlier stage resolved. The checks of the last stage (`check`) call `resolve` themselves, after every reference is known to resolve.
- **Scopes.** A module is known by its directory: `Node.module` is the extension's directory, or `None` for the base module and the ABIs. Each extension sees itself and its `depends` closure; the base sees no extension; the files of the ELF ABI and the C ABI are resolved seen from everywhere, by `check_references_from_everywhere`. A failure is `reference_scope`. An `augments` reference is resolved seen from the base, so it can name only a base item. A member set names the registers of its group that its module sees; from an ABI every register is seen.
- **Stages.** `isa` runs three stages: joining (pairing the additions, `depends`, the module order by `graphlib.TopologicalSorter`, resolving each `augments`, adding, joining layouts), then references, then checks. Joining ends by freezing every node of `isa`. `elf` and `c/abi` add their root to the tree they are given, freeze it, and run the last two stages on their own files.
- **Pairing.** An addition is paired with the list item whose directory, `isa/extensions/` joined with the item's name from the list, is the directory the addition was read at. A listed extension with no addition fails with `extension_addition` in its `extension.yaml`; an addition no listed extension pairs fails with `extension_unlisted`; a `depends` cycle fails with `extension_cycle` in each extension's `extension.yaml`.
- **Types of what an extension adds.** The base parent type is `ExtensionAdditionNode` (`bedrock.isa.node.extension_addition`); it has no builder, so that each subclass's `of` can take its own declaration. WAIT's node is `ModuleExtensionNode` (`bedrock.isa.node.module.extension`), after its declaration. Each other extension's is `ModuleNode` in `bedrock.<x>.node.module`. A list item's node, `ExtensionNode`, has its addition's children; the addition is not itself in the walk.
- **Augmentations.** What an extension adds to a base item is a record, not a node: `RegisterGroupAugmentation`, `ProcessorEventClassAugmentation`, `ControlRegisterAugmentation`, `ProcessorEventFrameAugmentation`. The base item's node holds those that name it, and their files, after the join. A fragment pattern may not write `0` or `1` (`augment_layout`).
- **Template registers.** A template register (`R{n}`, `F{n}`, …) is one node for each number, named by the number put in; all of them hold the template's file, at the template's directory.
- **D10.** The root `isa` node checks that no two registers of all modules share a role (`role_repeated`) and that every instruction's `flags` names fields of the layout of the one register whose role is `flags` (`flag_register`, `flag_name`). FP, FPTRANSA and VECTORFP check `fflags` the same way with the role `fflags`, through `check_float_flags` in FP's package.
- **D11, D24.** An instruction field with a `table` takes only names of the table in `allowed`, `excluded` and the `value` of an alias of its operand (`table_name`); a range runs in table order. `allowed` written as numbers on such a field fails. An EA form field's `allowed` is checked the same way.
- **D13.** A state record slot that saves registers takes their names, a member set expanded in its group's order as the record's module sees the group. Slot names do not repeat (`slot_repeated`), a member set names registers of its group (`member_unresolved`), and a presence field's `slots` names expanded slots (`slot_unresolved`). A stack record's register slot takes its register's name, and its names do not repeat.
- **D15.** The root `c/abi` node checks that every C type a helper returns or takes is the `name` of a type in `types.yaml`, not an alias (`c_type_unresolved`).
- **Member sets in the ABIs.** `elf/dwarf.yaml`, `c/abi/registers/preservation.yaml` and `return.yaml` check that a member set names registers of its group (`member_unresolved`).
- **VECTOR's sizes.** VECTOR's `SizeNode` subclasses the base `SizeNode` and is built with the base `of`; it states the references of a size whose bytes a CPUID field gives.
- **Module paths.** A node class's module has the path of its declaration's module with `node` for `declaration` (`bedrock.isa.node.size.main` for `bedrock.isa.declaration.size.main`). Types with no declaration of their own (the augmentation records, `FieldTableNode`, `ExtensionAdditionNode`, the helpers) sit beside the nodes that use them.
- **Helpers.** `NodeBitLayout` (a layout's references and pattern) and `NodeRegisterReferenceSet` (a register or a member set) are frozen dataclasses in the ISA node package that node classes use. `join_bit_layouts` in the common package joins a fragment layout to its base.
- **Step-2 code.** `SpecificationReferenceDeclaration.text` gives a reference as YAML writes it, for messages. `ScalarSetDeclaration.expand(domain)` gives the members of a domain a set names, in domain order, and the names it writes that the domain lacks.
- **Import contract.** The common node package `bedrock.node` imports no specification or module, only `bedrock.declaration`.
- **Tests.** `tools/tests/node_tree.py` loads the nine starting points, builds the three trees, and edits a copy of the YAML for each failure.

## Options considered

| Decision | Chosen | Turned down, with its cost on the same criteria |
|---|---|---|
| Path part of a file child | B: a literal in the parent node class; step 2 unchanged | A: a name in `Child`; reading it back needs `model_fields` (0054) or a field written into each declaration |
| Members | M1: records of the node's declaration | M2: a node class for each kind of member, ten or more, and the code that makes them |
| What an extension owns | G1: under its node, found by its path | G2: one merged list, each node with a path of its own; three state records of one name collide. G3: G1 with views across modules |
| Where an addition is found | P1: by the base path only; no reference uses the extension path | P2: both paths; a second unused path to one node |
| Joined layout | Y2: the node holds base and fragments; a method joins | Y1: a new base declaration made with every field written again, whose `references` is empty |
| Who joins an extension | T2: the base entry point, by directory; a module sees only its `depends` | T1: one package that imports everything; references outside `depends` are not caught without the same scope code |
| What the entry points take | I1: loaded declarations | I2: directories; the entry point is tied to reading files |
| Node base | A `dataclass` with `declaration` as a type argument; mutable while built, frozen after | N1 (lookup only) fills none of the uses. A frozen `dataclass` with `declaration` narrowed per kind (first chosen): a join copies every node from the root to the base item, and a method that adds gives a copy. pydantic models validate again for nothing; bigtree nodes are mutable and their attributes untyped |
| Kinds of a reference | Per place, checked at run time (5a) | L1: a node for every record with a reference; L3: the reference type carries its target, which extension records cannot write |
| What `resolve` returns | R1: a node, or a member record | R2: always a declaration; an added register is not in its base group's declaration, so three member sets do not resolve |
| A table of more than one kind | V1: a base parent kind with the entry names | V2: FP's `float_condition` subclasses `condition_code` by shape alone; V3: VECTORFP checks its tables apart |
| Finding every reference | F3: each file's declaration holds its references (0056); a reference no code resolves fails | F1: a missed place is never checked; F2: a missed place is checked for a target, not for its kind |
| When to stop | E2: after each stage that fails | E1: chained failures mixed in; E3: one failure a run |
| Error shape | O1: as step 2 | O2: an exception class for each failure, a shape only step 3 has |
| Method names | A noun only for a property; a verb for every method; `of` kept | Nouns for methods (`children()`, `node()`, `target()`): a name that does not say whether it is a value or work, unlike step 2, whose noun names are properties |
| A frame fragment slot's `name` | Removed from the YAML; the slot is the one `augments` names | Kept and checked to equal the slot's name: a key that only repeats `augments`. Kept and not read: a key nothing reads or checks |

The builder's calls were made without options put to the user.

## Consequences

- The whole specification builds: 917 nodes hold the 885 YAML files, and each of the 4,719 references resolves.
- A generator loads the nine starting points and calls the three entry points; there is no function that does both, and tests do the same in `tools/tests/node_tree.py`.
- A check that needs another file goes into a node's `check`, and a new reference place into its node's `references`; a place left out fails as `reference_unchecked`.
- References in TeX are not resolved; that is not step 3.
