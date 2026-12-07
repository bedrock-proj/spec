# 0043. The node tree joins the modules and checks what crosses files

Status: Accepted
Date: 2026-12-06
Source: Design "3단계: 노드 트리" (working document), decisions 1–6; conversations of 2026-12-06 and 2026-12-07 (sessions 4919038d and c7c8f8f5)

## Context

Step 2 reads each file into a declaration that holds its child files (0042) and the references written in it, and checks only what one file can show (0040). What needs another file is step 3: resolving the 4,719 references, joining what each extension adds to a base item (0034), and the checks of D10 (0011), D11 (0012), D13 (0014), D15 (0016) and D24 (0025). A declaration is the AST of one file; the node tree is a separate object tree made from those ASTs.

## Decision

The user decided:

- **Roots.** The tree has three roots, `isa`, `elf` and `c/abi`, named as a reference starts. There is no notion of chosen extensions: `isa/extensions/extension.yaml` lists every extension, the tree is always the whole specification, and a listed extension whose addition is not given is an error.
- **Path parts.** A file read in its parent's directory is a path part named by a literal (`size`, `frame`, `properties`, `return`, …). A list file, and a list of names under a record's key (0080), is transparent: its items are children of the directory. No path part is made from a file name.
- **Members.** A member (`#name`) is not a node. The node a reference's path reaches returns the record inside its declaration (a layout field, a table entry, a table field, an opcode space, a named value, a return class, a frame slot, a program property or bit).
- **Extensions.** What an extension owns is found only under its node, `isa/extensions/<X>/…`. What it adds to a base item (0034) is found only by the base item's path, and the group or class directory that adds is no node under the extension. Items are added after the base item's own in module order; a name the base item already has is an error. A layout fragment writes its letters on bits the base pattern leaves `_`. A node holds the base declaration and the fragment declarations, and a method gives the joined layout.
- **Module order.** Extensions are joined in `depends` order, and those of one rank in list order.
- **Frame fragment slots.** A slot of CFI's `event/record.yaml` writes `augments` and its layout, and no `name`: the slot it adds to is the one `augments` names. The fragment's `slots` is a plain list, not a list collection (0031).
- **Errors.** Step 3 has three stages: joining the modules, resolving the references, and the checks that cross files. Each stage collects every failure and stops before the next stage starts.

The builder made these calls and listed them for the user's review, without options put to the user. The user approved the scopes.

- **Scopes.** Each extension sees itself and the closure of its `depends`; the base sees no extension; the files of the ELF ABI and the C ABI are resolved seen from everywhere. A reference to a node its module does not see is a failure. An `augments` reference is resolved seen from the base, so it can name only a base item. A member set names the registers of its group that its module sees; from an ABI every register is seen.
- **Pairing.** An addition is paired with the list item whose directory, `isa/extensions/` joined with the item's name from the list, is the directory the addition was read at. A listed extension with no addition fails in its `extension.yaml`; an addition that no listed extension pairs fails; a `depends` cycle fails in each extension's `extension.yaml`.
- **Template registers.** A template register (`R{n}`, `F{n}`, …) is one node for each number, named by the number put in; all of them hold the template's file, at the template's directory.
- **Fragment patterns.** A fragment pattern may not write `0` or `1`.
- **Member sets in the ABIs.** `elf/dwarf.yaml`, `c/abi/registers/preservation.yaml` and `return.yaml` check that a member set names registers of its group.
- **Checks.** The checks of D10, D11, D13, D15 and D24 are the last stage; each of their records says what is checked.

## Options considered

| Decision | Chosen | Turned down, with its cost on the same criteria |
|---|---|---|
| Members | M1: records of the node's declaration | M2: a node class for each kind of member, ten or more, and the code that makes them |
| What an extension owns | G1: under its node, found by its path | G2: one merged list, each node with a path of its own; three state records of one name collide. G3: G1 with views across modules |
| Where an addition is found | P1: by the base path only; no reference uses the extension path | P2: both paths; a second unused path to one node |
| Joined layout | Y2: the node holds base and fragments; a method joins | Y1: a new base declaration made with every field written again |
| When to stop | E2: after each stage that fails | E1: chained failures mixed in; E3: one failure a run |
| A frame fragment slot's `name` | None; the slot is the one `augments` names | Kept and checked to equal the slot's name: a key that only repeats `augments`. Kept and not read: a key nothing reads or checks |

## Consequences

- The whole specification builds: 917 nodes hold the 885 YAML files, and each of the 4,719 references resolves.
- References in TeX are not resolved; LaTeX resolves them (0081).
