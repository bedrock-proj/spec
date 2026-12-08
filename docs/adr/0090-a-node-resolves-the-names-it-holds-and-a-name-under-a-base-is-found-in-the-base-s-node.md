# 0090. A node resolves the names it holds; a name under a base is found in the base's node

Status: Accepted
Date: 2026-12-08
Source: Conversation of 2026-12-08 (step 3 design, where a name is looked up)

## Context

The data has 10,533 references: 3,985 full paths, 141 relative paths (`./IMM`, 0061), 319 names under a base the place gives (`base` on the field, or a set's `collection`), and 6,088 names with no base. Where a name with no base is found depends on its place:
- an operand's name (`dst`, `cc`) and an operand's `width` (`size`): an operand of the same instruction (5,437);
- a flags `read` or `write` letter (`C`, `Z`, FP's `NV`): a layout field of the register the role node `isa/registers/role` names `flags` (FP's instructions' `fflags` letters: `fflags`) (445);
- an EA form component's `field` (`b`, `i`): a field of the same form (93);
- a table entry's `encoding` key (`cc`, `SIZE_BWLQ`, `order`): a field of the same table's `fields` (55);
- a register's `encoding` key: a field of its group's `fields` (`SREG`, `Rn`), or of the control register list's (`selector`) (41);
- a presence field's `slots` (`F0`, `FFLAGS`): a slot of the same record, once its `registers` slots are expanded from their `collection` (8);
- a template register's placeholder `n`: its own `array` (5);
- a page table's `root_level` (`L4`): its own linear address fields (2);
- an alias `value` (`T`): an entry of the table its `operand`'s field uses (1);
- ELF's `bits_of`: a property of the same file (1).

A path's `/` parts find a node, and what follows `#` is a member the node exposes (0089). A name under a base is something the base's node holds:
- a set's `collection: !ref isa/registers/GENERAL` and `R0`: the child node `isa/registers/GENERAL/R0`;
- a table field's `table: !ref isa/size#SIZE_BWLQ` and `B`: the base's node is `isa/size`, and `B` its member `isa/size#B`;
- a helper's names under `c/abi/types` and `int`: the member `c/abi/types#int`, an item under `types.yaml`'s `types`.

A relative path is the same: `./IMM` under `isa/ea/EA` is the child `isa/ea/EA/IMM` (0061).

## Decision

- Pass 2 fills, in the generated walk (0088), a reference by path, full or relative (0061), and a name under a base. The base's node is the base's path up to `#`. A name under it is that node's child, `<node>/<name>`, when the target type's `Paths` holds nodes, and its member, `<node>#<name>`, when it holds members (0089).
- A name with no base is resolved by the node whose declaration holds it. The node makes the target's path from what it knows and finds it in the target type's `Paths` (0089); the scope is checked as for a path (0043).
- Each node kind resolves its own names:
  - an instruction: its operands' names and widths; the flags letters, in the layout of the register the role node `isa/registers/role` names `flags`, and the `fflags` letters in that of the one it names `fflags` (0092); an alias `value`, in the table its `operand`'s field uses;
  - an EA form: its components' fields;
  - a table: its entries' `encoding` keys;
  - a register: its `encoding` keys, in its group's or its control register list's `fields`; a template register's placeholder, in its `array`;
  - a record: its presence slots, after it expands its `registers` slots by following their `collection`;
  - the page table: its `root_level`;
  - ELF's properties: `bits_of`.
- The generated walk fills a base before the names under it. Each node resolves its names after the walk, since a name may be found through a path: an alias through its field's `table`, a presence slot through a `collection`.
- The generated walk passes over a name with no base. After pass 2, a reference with no target is a failure at its place.

Decided by the user: a node resolves the names it holds ("그 정도는 노드 안에서 처리가 가능하지 않을까 싶은데"), the flags letters, encoding keys and alias values too ("그거도 그냥 해당 노드가 찾아서 풀어주면 될 거 같은데"); the record node expands its slots, and an unresolved name is caught by a check after pass 2 ("ㅇㅋ 1로 ㄱㄱ"); a name under a base found by one rule, as the base node's child or member ("/로 구분하는 건 노드의 위치를 찾는 거고 # 뒤로는 해당 노드가 노출한 내부 객체를 얘기하는 거 아님? 기준마다 다른 게 아니라 한 기준이어야 하는 게 맞지 않나", "ㄱㄱ"). The builder's calls: the walk filling a base before its names, and the nodes resolving after the walk.

## Options considered

Where a name with no base is looked up:

| Criterion | A. From the current node outward | B. A base attribute on every place | C. The node that holds it |
|---|---|---|---|
| How the place is found | One rule: the target type's `Paths`, from the current node through its parents | Written on each place | Written in each node kind's code |
| Ambiguity | A name found at two levels must fail | None | None |
| What the walk carries | The current node's path | Nothing | Nothing |
| Flags letters | Not found: the flags register is no ancestor of the instruction | An attribute that names the role | The instruction node finds the role register |
| Code | One rule, and the flags case | An attribute on each name place | Each node kind that holds names |

When the register slots are expanded for presence names:

| Criterion | A stage between augment and pass 2 | Pass 2 run twice | The record node, as it resolves its names |
|---|---|---|---|
| Walks | One more stage | Two | None more |
| What must be marked | Pass 2 skips the `collection` references | Which references come first | Nothing |

Where a name under a base is found:

| Criterion | One rule: the base's node's child or member | Each base's node resolves its names |
|---|---|---|
| Who resolves | The generated walk | The code of each node kind a base names (group, table, C types) |
| `/` or `#` | The target type's `Paths`: nodes or members | Written in each node's code |
| Code | One join | One for each kind |

How a name a node leaves unresolved is caught:

| Criterion | ① A check after pass 2 | ② A compile error |
|---|---|---|
| How | A reference with no target fails at its place | The walk carries the node type; a name needs the node to implement resolving its `Target` |
| Caught | By the test that reads the real data | When compiling |
| Cost | One check | An impl for each node kind and each target type its declaration holds, names or not |

## Consequences

- 0046's "the walk cannot miss a reference" holds for references by path and names under a base; a name with no base is caught by the check after pass 2.
- The check of D13 that every presence slot names an expanded slot is the record node's resolving.
