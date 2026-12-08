# 0088. Generated walks build the nodes and resolve the references

Status: Accepted
Date: 2026-12-08
Source: Conversation of 2026-12-08 (step 3 design, passes 1 and 2)

## Context

Pass 1 makes a node for each child a declaration reads (0049); which fields are children, and their directories and path parts, are written once, in `#[child]` (0086). Pass 2 visits every reference once and fills its target (0046). 0046 chose derive-visitor's `Drive` for pass 2's walk, so that leaving a field out needs `#[drive(skip)]`. `Drive` hands its visitor `&dyn Any`, and the visitor downcasts to concrete types; a reference is `Reference<Target>` for many targets (`Register`, `LayoutField<IndexKind>`, `dyn Width`…), so a visitor that finds them all would list every target type (0077), or keep the target type as a run-time value.

## Decision

- `#[declaration]` gives every declaration type two walks, through every field:
  - `Children<'d, Builder>` (`engine/declaration/src/building/`): a child with a `part` is handed to `Build<'d, Child>` with its path below the current node; a child without one, and every other field, is walked into; a `Directory` hands each item to `Build<Item>` under its name, an item read as an addition being walked at that path (0048); a value walks nothing.
  - `References<Resolver>` (`engine/declaration/src/reference/`): a `Reference<Target>` by path, or a name under a base, is handed to `Fill<Target>`; a name with no base is left to the node that resolves it (0090).
  - A range of references, once its two ends are walked, is handed to `Fill<Target>::fill_range` with both ends and the range's place (0091); its default does nothing, so only a resolver that checks ranges writes it (D24). A range with an open end, and a range of numbers, hand nothing.
- The tree crate implements `Build<Declaration>` for each node kind (a generic declaration once, holding `&'d dyn` its trait) and `Fill<Target>` for each target type (0089). A child type without `Build`, or a target type without `Fill`, does not compile.
- Pass 2 walks the declaration tree once from the nine starting points (0042); each reference is visited once, a template register's too. The walk knows the module from its starting point, and `Fill` checks the scope (0043).
- derive-visitor is no longer a dependency.

Decided by the user: pass 1's walk generated from `#[child]` (B); pass 2's walk generated and typed (P2). Decided by the user: the `References` walk hands each range to its resolver ("A. References 걷기가 범위를 건넴"). The builder's calls: the trait names `Children`, `Build`, `References`, `Fill` and the directory `building/`.

## Options considered

Pass 1:

| Criterion | A. Each node's `of` reads its children by hand | B. A walk generated from `#[child]`; `Build` for each kind |
|---|---|---|
| Where the children are written | `#[child]` and each `of` | `#[child]` |
| A child left out | A node and the references below it go missing silently | Does not compile |
| Generic declarations | An `of` for each type | One `Build` impl |

Pass 2:

| Criterion | P1. `Drive`, and a `TypeId` in each reference | P2. A generated, typed walk; `Fill<Target>` |
|---|---|---|
| When the target type is known | At run time | At compile time |
| A target type without a `Paths` | Fails at run time, only where the data has one | Does not compile |
| A reference left out | Cannot happen (`#[drive(skip)]` needed) | Cannot happen (every field is walked) |
| The `Paths` | `HashMap<TypeId, Box<dyn Lookup>>`, downcast | A tree field for each target type |
| derive-visitor | Kept | Dropped |

How a check reaches every range of names (the user chose A):

| Criterion | A. The `References` walk hands each range | B. Pass 1 keeps each range | C. A third generated walk |
|---|---|---|---|
| Declaration crate | `fill_range` on `Fill`, with an empty default; the range's walk calls it | `Set`'s `Children` hands each range to `Build` | `#[declaration]` generates a `Ranges` walk |
| Existing resolvers | Unchanged | Unchanged; `Assembled` keeps a list of ranges | Unchanged |
| Ranges inside additions | Reached: the walk already walks additions | Not yet known | A walk for additions too |
| Walks | Two | Two | Three |

## Consequences

- 0046's walk by `Drive` is replaced by `References`; its rule that no reference can be missed stands.
- `Declared` no longer asks for `Drive`.
