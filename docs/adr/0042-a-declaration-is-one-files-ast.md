# 0042. A declaration is the AST of one file

Status: Accepted
Date: 2026-12-06
Source: Design "2단계 다시: Declaration의 자기 파일과 자식" (working document); conversation of 2026-12-06 (session 4919038d); commits e7e492ff2, a070114d9, b153a8602, 2b8575cc6, 66e56dcbd, 152699417, 6a341001e, be14c6ceb

## Context

A declaration is the AST of one file, as a compiler's AST is what it reads from one source file. The node tree, an object tree made from these ASTs, is the next step, and it needs the ASTs joined. Until now a declaration knew no other file.

The first design of the node tree put a node layer above the declarations. It followed the directories and derived locations from names: a field name as the file name, and a directory name without its `s` as the list file name. It took the presence of a file for its kind. The user rejected locations and kinds judged by names or by a file's presence (0053).

The three top directories, `isa/`, `elf/` and `c/abi/`, have no file of their own. Some files exist in some directories only: an event's `error_code.yaml` (2 events), an event class's `event.yaml` (not in `INTERRUPT` and `NMI`) and a CPUID leaf's `index.yaml` (not in `IMPLEMENTATION/DIRECTORY`). Each extension's `extension.yaml` was already read with a base type. The YAML is frozen.

## Decision

The user decided:

- A declaration is the AST of one file. It has its own file, or none. A declaration with no file holds only children: `isa/`, `elf/`, `c/abi/`, an extension's directory and others.
- The same file name can be different types in different directories: `isa/registers/GENERAL/register.yaml` is a list, `isa/registers/GENERAL/R{n}/register.yaml` a register. The child field above it says which.
- A child is a field. Its type is the child's declaration type, required or optional. The field gives the child's directory, relative to the parent's (`.` for the same one), and the child's file (0086).
- A child's directory may be more than one level below its parent's (`event/error_codes`). A module holds the children of its `registers/` and `event/` directories itself; those directories have no declaration of their own. The user made this change on 2026-12-07.
- An optional child whose file is absent is none. A required child whose file is absent is an error. A child field takes no key in its parent's file; a YAML key for it is an error.
- A list file holds its items: each name in the list is an item, read at `<name>/` from the item file its place names (0086). The names come from the list's data. Names under a key of a record are read the same way, beside that record's file (0080).
- Locations and kinds come only from the types. Nothing is derived from a name or from whether a file exists.
- Reading starts at nine places: the base module (`isa/`), what each of the six extensions adds in its directory (`isa/extensions/<name>/`, without its `extension.yaml`), the ELF ABI (`elf/`) and the C ABI (`c/abi/`). Together they read each of the 891 YAML files once.
- The base `extensions` list, `isa/extensions/extension.yaml`, holds each `isa/extensions/<name>/extension.yaml` as an item, read with a base type. The base never reads what an extension adds. The user made this change on 2026-12-06 while designing step 3.
- An extension with types of its own has its own declaration type. WAIT has none; it uses a base declaration whose only child is `instructions/` of the base type.
- Every file that fails is collected, and all are reported at once.
- Every declaration keeps the place it was read at (0091).
- A file's same-file name checks (0041) use that file's names only.

The builder's calls, which the user approved with the design:

- A file that is not YAML, or whose root has the wrong shape, has nothing below it read; a list file's item names are then unknown. No directory is searched.
- A listed name whose directory or file is absent is a missing required child. A directory the list does not name is not checked: finding one would mean searching the directory and telling it from the other child directories there.
- Each crate's module declaration is `module::Module` (the base, FP, VECTOR, CFI). The base declaration whose only child is `instructions/` is `instructions::Instructions<Instruction>`, generic over the instruction type: WAIT uses it as it is, FPTRANSA and VECTORFP with their instruction types. The user approved these names on 2026-12-07.

Decided by the user; the builder's calls are listed above.

## Options considered

Who knows where a file is (the user chose B):

| Criterion | A. A node layer above the declarations follows the directories | B. A declaration holds its own file name, and its children's types and relative directories |
|---|---|---|
| A file's location | From names: a field name as the file name, a directory name without its `s` as the list file name | From the types |
| A file's kind | From whether the file exists | From the type of the child field |

Directories with no file of their own, `isa/`, `elf/` and `c/abi/` (the user chose C):

| Criterion | A. A new root YAML file | B. A separate root that exists only in code | C. A declaration whose own file is none |
|---|---|---|---|
| YAML | Changed; the freeze would be lifted | Unchanged | Unchanged |
| What the root is | A declaration of the new file | A root of its own, apart from the declarations | A declaration like the others |

The directories `registers/` and `event/` of a module, which have no file of their own (the user chose B on 2026-12-07):

| Criterion | A. A declaration for each directory | B. The module holds their children |
|---|---|---|
| Types | One for `registers/`, one for the base `event/`, one for an extension's `event/` | None |
| The module's children | One for each directory | One for each child of the two directories (`registers`, `register_formats`, `event_classes`, `error_codes`, `frame`, `frame_types`) |
| A child's directory | One level (`formats`, `error_codes`) | Up to two levels (`registers/formats`, `event/error_codes`) |
| Paths (0043) | The same | The same |

Files that exist in some directories only, such as an event's `error_code.yaml` (the user chose C):

| Criterion | A. Write in the YAML whether a file is a fragment | B. Judge by whether the file exists | C. An optional child |
|---|---|---|---|
| YAML | Changed; the freeze would be lifted | Unchanged | Unchanged |
| A kind judged by a file's presence | No | Yes | No; an absent file means only that there is no child |

The type of an extension's declaration (the user chose D):

| Criterion | A. The base `extensions` list chooses it by a directory-name-to-package rule | B. The base list chooses it by a table in an assembly package | C. The base list chooses it by entry points | D. No choice: each extension's declaration is a starting point of its own |
|---|---|---|---|---|
| What gives the type | The extension's directory name | The table | Packaging metadata | The code that reads the extension, which uses its types |
| A type from a name | Yes | Not recorded | Not recorded | No |

Broken files (the user chose B):

| Criterion | A. Stop at the first error | B. Collect every file's errors and report them at once |
|---|---|---|
| Reported in one run | The first failed file | Every failed file, except below a file that fails to parse |

Where the children are held (the user chose B):

| Criterion | A. A structure outside the declaration: the declaration and its list of children | B. Fields of the declaration |
|---|---|---|
| Static types of the children | Lost | Kept; each child field has its type |
| Agrees with "a declaration holds its children optionally" (the user) | No | Yes |

## Consequences

- A test of `bedrock_c_abi` reads from the nine starting points and checks that each of the 891 YAML files is read exactly once. It counts the files with `Context::take_read_paths`, which exists only under the feature `read-log`.
- Checks that need another file (references, `flags`, `table`, C types, D13, merging an extension) are the node tree, step 3 (0043).
- A directory that no list names is not reported.
- The base's extension record keeps `description` and `depends` and has no children.
- A child of one of several types has one file name, and a key in it chooses the type (0038).
