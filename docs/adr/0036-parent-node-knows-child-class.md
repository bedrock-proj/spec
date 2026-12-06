# 0036. A parent node's type knows its children's class

Status: Accepted
Date: 2026-12-06
Source: Engine structure design ("Which class reads a file", §4); conversation of 2026-12-06 (session a37913f7, messages 638–661)

## Context

A file must be read with the right class: `isa/extensions/FP/instructions/FADD/instruction.yaml` with FP's `InstructionDeclaration`, a WAIT instruction with the base's, since WAIT adds nothing.

## Decision

The type of the parent node that has a file as its child knows the child's class. The code's type tree follows the nodes of the declaration tree: a module's root node, collection nodes and item nodes, each parent type statically holding its children's classes (the collection `instructions` knows its child is that module's `InstructionDeclaration`). The loader walks a file path down from the specification root and at each step asks the parent node's type for the next child's class; it does not read the parents' files, so loading one file stays one file. At the module boundary the base's `extensions` collection knows only that its child is an extension (an abstract extension root type); each extension's root node type inherits it in that extension's engine, and the loader picks it by the directory-name-to-package rule (0030). Picking is all it does at run time; it assembles no class. Each specification has its own root node.

Decided by the user, who proposed it, and said that at the module boundary the collection needs to know only that the child is an extension.

## Options considered

The builder's options before the user's proposal:

| Criterion | A. The caller chooses | B. The loader chooses | C. Both |
|---|---|---|---|
| Entry | `load(path, model: type[T]) -> T` | `load(path) -> Declaration` | B's `load(path)` looks up the class in a table and calls A's |
| Return type | The class the caller gave | A union of every kind; the caller narrows with `isinstance` | Either |
| Path-to-class table | None; each caller chooses | A static table per module | As B |
| Next step (loading many files) | Needs a table then | Uses the table | Uses the table |

With the parent node knowing the class, the table, the `depends` lookup order and the clash rule are not needed.

## Consequences

- Still open: how collection nodes sit in the code tree (a directory per collection, a collection type in the item's `main.py`, or one common generic `Collection[ItemT]`), and where WAIT's root node type goes.
- Builder's call: two entry points; one walks node types and returns a static type at each step, and one takes a path string, returns the common base type of all nodes and is a thin shell over the first.
- Each specification's own root node; the node tree and loader are step 3.
