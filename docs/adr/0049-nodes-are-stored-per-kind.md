# 0049. Nodes are stored per kind

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

Step 3 turns the declaration tree into the node tree (0043): pass 1 builds the tree and joins the extensions, pass 2 resolves the references (0046), and a last stage runs the checks that need another file. In the deleted engine one value meant both the base module and the ABIs, one node type for modules did too much, the extension node had special handling, a path part was written twice, the ABI entry point changed the tree it was given, and tables found objects by their identity. A kind an extension widens holds declarations of several modules (0047).

## Decision

Shape:

- Each node kind has its own type (`instruction::Node` in the assembly crate). The ISA node types are in the assembly crate; the ELF and C ABI node types are in their crates (0044).
- A node of a kind an extension widens holds its declaration as a trait object of that kind (0077): an instruction node's declaration is `&'d dyn AnyInstruction`, the base's, FP's or FPTRANSA's instruction declaration. No type lists the modules; a new module needs no change in the assembly crate's types.
- A node borrows its declaration (`&'d`) and holds its children's `Id`s and its module. The declaration tree outlives the node tree; tree and node types have the lifetime parameter `'d`.
- The N nodes of a template register (`R{n}`) borrow one declaration.
- A tree has one `Vec` for each kind; `Id<K>` is an index into the `Vec` of kind `K`.
- A tree has a table from path to node for each kind, `Path → Id<K>`. A reference knows its target's kind (0046) and resolves in that kind's table. A place that takes any of several kinds (`Reference<dyn Entry>`, 0077) resolves in the table of that trait, which holds every node whose kind implements it as `&dyn`. No type lists the kinds. The ISA tables are in the assembly crate; the ELF and C ABI crates add the tables of their root and reach the ISA's through the tree they are given. References inside the ABIs (`code_model` → relocations, `call_relocation` → `elf` relocations, `types.return_class` → `c/abi/registers/return#INDIRECT`) and into the ISA are resolved through these tables.
- An ISA node holds its `Module`: the base or an extension's `Id`. ABI nodes are in their crate's own `Vec`s, so no value means both the base and an ABI.

Pass 1:

- A node is made from its declaration by `of` (0052).
- Path parts follow 0043. A part's name is written as a literal once, in the step 2 child attribute (`#[child(directory = ".", part = "size")]`), and node building uses the value the derive gives. A field name is not a path part (0053).
- An extension node, `isa/extensions/<X>`, is one kind. It borrows the declaration of the base list's item and the declaration read in that extension's directory, and its children are the latter's. Nothing else treats it differently from other nodes.
- Roots, template registers, pairing and module order follow 0043; joining follows 0048.

Stacking the trees:

- `bedrock_assembly` builds the `isa` tree. `bedrock_elf` takes it and builds a tree with the `elf` root added; `bedrock_c_abi` adds `c/abi` the same way.
- A tree it is given is not changed. The new type owns or borrows the lower tree, and pass 2 and the checks run only on the files of the added root.

Decided by the user: a type for each node kind; for a kind an extension widens, a declaration field that is a trait object of that kind, and no closed enum of node kinds ("응, 바꿔", 2026-12-07, replacing the closed enum of every module's declaration); ISA node types in the assembly crate and ABI node types in their crates; a `Vec` for each kind with `Id<K>` as the index; nodes borrow declarations; the ABI crates above the assembly crate; pass 1 and pass 2. The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: a path table for each kind and for each trait a place takes, the ABI tables reaching the lower tree's, and the ABI references resolved through them; the path part's name as a literal in `#[child(directory, part)]`; the extension node as one kind that borrows both declarations; whether a stacked tree owns or borrows the lower tree (open).

## Options considered

Storage:

| Criterion | A `Vec` for each kind, `Id<K>` its index | One array of an enum |
|---|---|---|
| Taking a node out | Not recorded | A `match` each time |
| A wrong kind | Not recorded | A run-time error |

Nodes of a kind an extension widens:

| Criterion | One node type for each kind in the assembly crate, its declaration a trait object | Its declaration a closed enum of every module's | A `Vec` for each module's type |
|---|---|---|---|
| A new module | No change in the assembly crate's types | A variant added to each widened kind's enum | A new `Vec` |
| What lists the modules | Nothing | Each enum | The tree's fields |
| Reading a field only one module has | Through the trait | A `match` on the enum | Directly |
| Type parameters in the base | None | None | Every place that can hold nodes of several modules is generic over the assembly crate's enum; the parameters spread through the base |

How a path finds its node:

| Criterion | A table for each kind and for each trait | One table giving a closed `NodeId` of every kind |
|---|---|---|
| What lists the kinds | Nothing | `NodeId` |
| A reference to one kind | Looked up in that kind's table | A `match` from `NodeId` to `Id<K>` |
| A place taking several kinds | The trait's table, `&dyn` | A `match` over the variants it takes |
| A stacked tree | Adds its tables; the lower tree's stay | Its `NodeId` wraps the lower one in a variant |

Nodes and declarations:

| Criterion | A node borrows its declaration (`&'d`); pass 2 walks the declaration tree once | Content and children owned apart |
|---|---|---|
| Types made for each declaration | Not recorded | Two generated types |
| A template register (`R{n}`) | N nodes borrow one declaration | Its declaration copied, or kept apart |
| Lifetime parameter | `'d` on tree and node types | Not recorded |

## Consequences

- A node's kind is in its type, and its module is a `Module` value; neither is looked up by identity.
