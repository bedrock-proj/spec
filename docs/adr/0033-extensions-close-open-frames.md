# 0033. Extensions close open frames, only where they widen a place

Status: Accepted
Date: 2026-12-06
Source: Engine structure design ("How an extension widens the base", §3, §6); conversation of 2026-12-06 (session a37913f7, messages 190–374; session b32f3130, messages 1188–2292; session 1c58a540, messages 1188–1695); commit ab90345cb

## Context

Extensions add keys to base records (instruction `fflags`, `accuracy_contract`; fixed `base`, `index`, `displacement`, `stride`, `scaled`; payload `values`; size `format`), add words to base places (register `role: fflags`, EA form `kind: float_immediate`, fixed `kind: address`, payload `kind: float_constant` and `displacement`), and add a branch (size `bytes: {field, unit}`). VECTORFP stands on FP and VECTOR (0021). The base must not know extensions, each extension writes its own additions in its own place, the types should match the inventory one to one (0032), and type checkers must see every field (0029).

Experiments outside the repository showed: a nested class in a pydantic model is not a field; adding top-level keys by inheritance works; mypy and pyright both reject redeclaring a `kind` `Literal` wider in a subclass; mypy accepts and pyright rejects narrowing a nested field's type in a subclass ("Variable is mutable so its type is invariant"), even with `frozen=True`. So inheritance cannot add a word or a branch deep inside; adding a branch is not a subtype relation in any language.

## Decision

As close to one to one as possible, splitting only where that cannot hold:

- A record that has a place an extension widens is an open frame (`Generic…[parameter]`), and each module has a closed class. A place where an extension adds a word or a branch is the parameter (register `role`, EA form `kind`, fixed and payload `kind`, size `bytes`). A record to which an extension adds keys gets them as fields written directly in that extension's closed class.
- Records on the path from the file's root to that place also open their child place as a parameter (instruction → form → fixed and payload; size → `sizes` item). Records off the path are not opened, and extensions use the base classes.
- Parameters are covariant and the fields holding them are `Sequence`. A parameter taking a record is bound by that record's open frame; a parameter taking words has no bound.
- Closed classes have the same name in every module (`InstructionDeclaration`); in the base, the closed class is in the open frame's file.
- An extension on one module (FPTRANSA) may inherit that module's closed class. An extension on two modules (VECTORFP) inherits neither: it closes the open frames itself and writes the words and keys of both again, since a closed class's parameter cannot be widened in a subclass. A test checks that VECTORFP's classes take exactly the keys and words of FP and VECTOR.
- Ownership follows the concept: a base concept that an extension happens to use first is the base's (`forms[].implicit`, `forms[].required_cpuid`, `tbd`, state record presence fields); a concept only that extension has is the extension's. The base's closed classes reject extension keys and words; an extension's closed classes take only its own and those of the extensions it depends on. No separate check function.
- The base imports no extension; an extension imports only the extensions in its `depends` (import-linter contract).

Decided by the user: registration was dropped because type checkers cannot see it; "as one to one as possible, split only where it cannot be"; VECTORFP closes the open frames itself (option C); the drift test. The ownership table was the builder's recommendation, which the user accepted.

## Options considered

| Criterion | Base has everything + check after load | Inheritance | Registration | Generic frames + closing per module (widened places only) |
|---|---|---|---|---|
| Types one to one with the inventory | Yes | Classes split at every extension place | Yes (gathered at run time) | One more class per module only for widened places and their path |
| Adding a word deep inside (`forms[].payload[].kind`) | Written in the base `Literal` | Rejected by type checkers | Register one branch | Open every frame on the path, fill that place's parameter |
| An extension on two (VECTORFP) | Nothing to do | Multiple inheritance per level | Gather the registrations | List both modules' branches and keys again |
| When a file that breaks ownership is caught | When the post-load check is called | During load | During load | During load |
| Seen by mypy and pyright | Yes | Yes | No | Yes |
| Extra code | Ownership table, one check function | Intermediate classes | Registry | Open frames and closed classes per module |
| Base code knows extensions | Yes | No | No | No |

Code generation (writing the schema as data and generating merged classes) was also considered; it adds a generator and a check that generated files are in sync. The checking variant of the first column included checking during load through pydantic's validation context. Hand-written Python types cannot have all four of "the base knows no extension", "an extension writes its own in its own place", "types are one to one" and "type checkers see every field" at once.

The path to this: registration was first recommended and dropped; generic frames with mixins for added keys were chosen; mixins were then removed; the code was then found split at places no extension widens; the design was settled as above.

For VECTORFP: A. extend VECTOR's closed class and write `fflags` (takes VECTOR form kinds, rejects FP `float_constant`); B. extend FP's (rejects VECTOR form kinds); C. close the open frames directly (takes both; one more file and the base branch list written again).

## Consequences

- The design's §9 list of mismatches was fixed in commit 439120d92; the VECTORFP drift test is commit ab90345cb.
- This amends the conversation's earlier ADR-1 (VECTOR kinds into VECTOR, 0039): the branches stay VECTOR's, while their record shape and VECTORFP's classes change.
- When FP or VECTOR adds a key or word, VECTORFP must be changed too; the drift test catches a missed one.
