# 0043. The node tree joins the modules and checks what crosses files

Status: Accepted
Date: 2026-12-06
Source: Design "3단계: 노드 트리" (working document), decisions 1–6; conversations of 2026-12-06, 2026-12-07 and 2026-12-08 (sessions 4919038d, c7c8f8f5 and 7d0d527c)

## Context

Step 2 reads each file into a declaration that holds its child files (0042) and the references written in it, and checks only what one file can show (0040). What needs another file is step 3: resolving the references, joining the declarations every module writes at one path (0092), and the checks of D10 (0011), D11 (0012), D13 (0014), D15 (0016) and D24 (0025). A declaration is the AST of one file; the node tree is a separate object tree made from those ASTs.

## Decision

The user decided:

- **Roots.** The tree has three roots, `isa`, `elf` and `c/abi`, named as a reference starts. There is no notion of chosen extensions: `isa/extensions/extension.yaml` lists every extension, the tree is always the whole specification, and a listed extension whose addition is not given is an error.
- **Path parts.** A file read in its parent's directory is a path part named by a literal (`size`, `frame`, `properties`, `return`, …). A list file, and a list of names under a record's key (0080), is transparent: its items are children of the directory. No path part is made from a file name.
- **Members.** A member (`#name`) is not a node. The node a reference's path reaches returns the record inside its declaration (a layout field, a table entry, a table field, an opcode space, a named value, a return class, a frame slot, a program property or bit).
- **Extensions.** A path does not depend on the module: an extension's directory `isa/extensions/<X>/` is no path part, so its declarations are found under `isa/` as the base's are, and each keeps its module (0092). Declarations of several modules at one path join in module order (0048, 0092): collections item by item by name, a layout's letters only on `_` bits, any other key written by one module only. The joined layout is kept at the path of what holds it (0048).
- **The extension node's module.** The node `isa/extensions/<X>` is an item of the base's list of extensions, so its module is the base; what is under it is the extension's. A `depends` in `extension.yaml` is resolved seen from the base and names an extension node the base sees (2026-12-08, step 3 task 9: "확장 노드의 모듈은 Base").
- **Module order.** Extensions are joined in `depends` order, and those of one rank in list order.
- **Frame slot additions.** A slot of CFI's `event/record.yaml` writes the `name` of the frame slot it adds to and its layout; slots join by name (0092).
- **Control register list.** `isa/control_registers` is a node that holds the list record (`control_register.yaml`). Its registers, the base's and those CFI adds, are its children, and their `encoding` keys name its `fields`, as a group's registers name the group's. No builder state carries the list. The child field says so with `node`: `#[child(directory = "control_registers", file = "control_register.yaml", node)]` is the node at its directory, as a directory item's file is ("디렉터리가 노드인 표시").
- **Pairing.** An addition is given the name of its extension, and is paired with the list item of `isa/extensions/extension.yaml` that has that name. No file system path takes part.
- **Errors.** Step 3 runs in stages: joining the modules (pass 1), resolving references by path and names under a base (pass 2, 0046), the names with no base that nodes resolve (0090), and the checks that cross files. Each range a stage fills is checked to run forward before the next stage (D24, 0025), and a reference left empty fails before the checks. Each stage collects every failure and stops before the next stage starts.

The builder made these calls and listed them for the user's review, without options put to the user. The user approved the scopes.

- **Scopes.** Each extension sees itself and the closure of its `depends`; the base sees no extension; the files of the ELF ABI and the C ABI are resolved seen from everywhere. A reference to a node its module does not see is a failure. A member set names the registers of its group that its module sees; from an ABI every register is seen.
- **Failures of joining.** A listed extension with no addition fails in its `extension.yaml`; an addition that no listed extension pairs fails; a `depends` cycle fails in each extension's `extension.yaml`.
- **Template registers.** A template register (`R{n}`, `F{n}`, …) is one node for each number, named by the number put in; all of them hold the template's file, at the template's directory.
- **Joined layouts.** A later module's layout pattern may not write `0` or `1` (0092).
- **Member sets in the ABIs.** In `elf/dwarf.yaml`, `c/abi/registers/preservation.yaml` and `return.yaml` a member set names registers of its group: pass 2 finds a name under `collection` only as the group's child (0090), so a name outside the group fails `NoTarget`, and no other check is made.
- **Checks.** D15's type names are names under a base, which pass 2 resolves; D11 and D13 fail where a node resolves its names (0090); D24 is checked after each stage that fills ranges; the widths of field values, list codes, descriptor selectors and the frame's event code (0079, 0085) are the last stage. Each of their records says what is checked. D10's flags letters are names a node resolves (0090); two modules cannot name one role, since each module's role record has its own keys (0011).

## Options considered

| Decision | Chosen | Turned down, with its cost on the same criteria |
|---|---|---|
| Members | M1: records of the node's declaration | M2: a node class for each kind of member, ten or more, and the code that makes them |
| Joined layout | Y2: kept at its holder's path with the additions; it gives the joined bits and fields (0048) | Y1: a new base declaration made with every field written again |
| When to stop | E2: after each stage that fails | E1: chained failures mixed in; E3: one failure a run |
| Control register list | A node, the registers' parent | Each register holds its fields' owner: builder state at two places, set again for CFI's addition. Unchanged (group by its node, control registers by a list the builder hands down): two ways to find fields and hidden state |
| Pairing | By the list item's name, which the addition is given | By the full declared path (`isa/extensions/CFI`), which the addition is given: the same with a longer key. By the directory the addition was read at: a file system path, which the engine has no root to join, so it would infer one |

## Consequences

- The whole specification builds: 914 nodes hold the 899 YAML files, and each of the 10,497 references resolves: 4,090 by path, 319 names under a base and 6,088 names a node resolves. The 4,117 `!ref` of the YAML give the 4,090 paths: a member set's `collection` names the base of its names and is no reference (28), and PC's `reset` is read as both `cold` and `warm` (one more).
- References in TeX are not resolved; LaTeX resolves them (0081).

The module of an extension node (the user chose A on 2026-12-08):

| Criterion | A. The base's | B. The extension's, seen from everywhere | C. The extension's; `depends` left out of the base's walk |
|---|---|---|---|
| Scope rules | Unchanged | One exception for one node type | Unchanged |
| Generic code | Names no type | The resolver names the extension type | A new `#[declaration]` attribute to skip a field |
| Finding an extension's module | Its place in the module order | The node's module | The node's module |
