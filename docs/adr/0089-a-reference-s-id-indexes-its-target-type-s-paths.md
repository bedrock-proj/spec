# 0089. A reference's `Id` indexes its target type's `Paths`

Status: Accepted
Date: 2026-12-08
Source: Conversation of 2026-12-08 (step 3 design, what `Id<Target>` points at)

## Context

0046 keeps a reference's target in the reference, as `Id<Target>`, and 0049 made `Id<K>` an index into the `Vec` of node kind `K`. Since 0076 `Target` is the declaration type of what the place yields, and many targets are not nodes: of the 4,117 `!ref` written in the YAML, 1,716 name a member (`isa/opcode_space#LONG`, `isa/size#Q`, `isa/data_formats/EVENT_CODE#CLASS`, `isa/control_registers/PTCR#TT.LA56`), and some name anything implementing a trait (`dyn Width`, `dyn AnyField`). A `LayoutField` is held by six kinds of node: data formats, registers, control registers, the frame record, CPUID indices, the page table.

## Decision

- `Reference<Target>` holds its path, its place and `target: Cell<Option<Id<Target>>>`. `Reference::resolve(&self, tree)` gives `&Tree::Found` for a tree that implements `Resolve<Target>`.
- `Id<Target>` is an index into the tree's `Paths` of `Target`s. A `Paths<Target, Found>` (`engine/assembly/src/tree/paths.rs`) maps paths to `Id`s and holds what each finds:
  - for a node kind, the node;
  - for a member, `Member<'d, Target>`: the borrowed declaration and the path of the node that holds it (M1);
  - for `dyn Trait`, `Member<'d, dyn Trait>`.
- `Resolve<Target>` (in `bedrock_declaration`) gives `Found` for an `Id`; the tree implements it for each target type, as it implements `Fill<Target>` (0088).
- A node's `Build` puts it, and its members, in the `Paths` of the target types they are: a size entry goes into the `Paths` of `Size`, `dyn Width` and `dyn Entry`. A member's paths are its holder's path with `#a` and `#a.b`.
- A `Paths` exists for each referable type (0076) and for each trait of `Reference<dyn Trait>` (0077). A place that takes only a reference (0076), such as an extension's `depends`, is filled from its target type's `Paths` like any other.
- Besides the `referable` mark (0076), no declaration of a module crate changes: a field is still written `T`.

Decided by the user: a `Paths` for each target type (proposed with the code of `Reference`, `Id`, `Resolve` and `Fill`, "ㅇㅋ"). The builder's calls: `Paths`, `Member`, `Found`. A reset value's register is a `Reference<Register>` (0077) and is found in the `Paths` of `Register`.

## Options considered

| Criterion | A `Paths` for each target type | The holder's `Id` and the member's position (0046 before) | A borrow `&'d Target` |
|---|---|---|---|
| A member whose holders are of several kinds | The entry holds its holder's path; no list of kinds | The `Id` must carry the holder's kind: an enum of kinds (ruled out, 0049) or a `Paths` for each trait of holders | — |
| Resolving | One index | Find the holder, then walk to the position, for each kind | Nothing |
| Declarations | Unchanged | Unchanged | A lifetime on every declaration type; filling needs `&mut` and `&` at once |
| Cost | A tree field for each target type, about 25 | Position types and the walk to them | Blocked by the borrow rules |

## Consequences

- 0046's member pointer (a node `Id` and a position) and 0049's "a `Paths` for each kind and for each trait" become one rule: a `Paths` for each target type.
