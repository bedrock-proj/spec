# 0032. Engine types follow the schema inventory one to one

Status: Accepted
Date: 2026-12-06
Source: Engine structure design (failure criteria, §2, §3); conversation of 2026-12-06 (session a37913f7, messages 425–606 and 2868–2927; session b32f3130, messages 984–1135; session 27bc2151, messages 1566–1574)

## Context

The schema inventory (0002) gives, for every kind of YAML file, every place and its type. The engine's types are written by hand and read by agents and type checkers, so the path of a file and the name of a type should say what they are.

## Decision

Types:

- A record of the inventory is one class and a place is one field. A record the inventory writes as one is not split by key combinations or `kind` words; which keys go with which `kind` is not in the inventory, so the types do not check it.
- Branches exist only where the inventory writes `A | B`. A branch that is a record is a class in a file of its own; the branch union (`Annotated[A | B, Discriminator(…)]`, telling branches apart by shape) is in the file of the class that has the place.
- The inventory's shared types are made once, in `bedrock.declaration`: text (LaTeX), assembly code, bit strings, references, reference sets, integer sets, layouts and layout fields, enumerated values.
- No constraint goes into a type that the inventory does not state.
- No base class is made because fields repeat; a parent needs an is-a relation and code that uses it.
- Only the places extensions widen are split per module (0033).

Files and names:

- A file holds one main type and a few small declarations used only in it. A directory's main type is in its `main.py`.
- From the path alone: the directories say which action (`declaration/`), the file name which type, and the nesting the main dependency between types. Path segments do not repeat a meaning; a literal repeat with a different meaning is fine (`ea/EA`).
- No file is named for a role (`closed.py`, `union.py`, `assembled/`).
- A type name has no module prefix (`IsaInstruction`, `FpFormKeys`); `as` in an import names it only where two modules' types meet in one file. A name is context, file name and the supertype as suffix (`EventClassDeclaration`, `LayoutFieldDeclaration`).

Decided by the user: one to one as far as possible and split only where it cannot be; one main type per file and directories by behaviour; `main.py`; no module prefix; the naming of context, file and supertype; no base class by shape. Opening one frame for places with the same shape and different words (`flags` and `fflags`, a layout field's `kind`) is the builder's call; that a context layout field's `kind` stays optional and the layout frame's field parameter has no bound are the user's choice (0041).

## Options considered

Not recorded.

## Consequences

- The design lists the places where the first code did not match the inventory (records split by keys or by `kind`, shared types made twice, constraints not in the inventory); they were fixed in commit 439120d92.
- Instruction and EA form fields are records of their own rather than children of the layout field (0041).
