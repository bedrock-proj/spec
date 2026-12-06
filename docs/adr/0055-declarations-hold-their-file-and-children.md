# 0055. Declarations hold their file and their children

Status: Accepted
Date: 2026-12-06
Source: Design "2단계 다시: Declaration의 자기 파일과 자식" (working document); conversation of 2026-12-06 (session 4919038d)

## Context

A declaration is the AST of one file, as a compiler's AST is what it reads from one source file. The node tree, an object tree made from these ASTs, is the next step, and it needs the ASTs joined. Until now a declaration knew no other file.

The first design of the node tree put a node layer above the declarations. It followed the directories and derived locations from names: a field name as the file name, and a directory name without its `s` as the list file name. It took the presence of a file for its kind. The user rejected locations and kinds judged by names or by a file's presence (0054).

Three directories have no file of their own: `isa/`, `elf/` and `c/abi/`. Some files exist in some directories only: an extension register group's `group.yaml` (new groups only), an event's `error_code.yaml` (2 events), an event class's `event.yaml` (not in `INTERRUPT` and `NMI`) and a CPUID leaf's `index.yaml` (not in `IMPLEMENTATION/DIRECTORY`). Each extension's `extension.yaml` was already read with the base type `ExtensionDeclaration`. The YAML is frozen.

## Decision

- A declaration read at a directory is a `DirectoryDeclaration`. Its class constant `FILE` is its own file in that directory, or `None` for a declaration made of children only (`isa/`, `elf/`, `c/abi/`, `isa/event/`, `isa/registers/`, an extension's directory and others). The same file name can be different types in different directories: `isa/registers/GENERAL/register.yaml` is a list, `isa/registers/GENERAL/R{n}/register.yaml` a register. The child field above it says which.
- A child is a field. Its type is the child's declaration type; its mark gives the child's directory, relative to the parent's (`.` for the same one); the file is the child type's `FILE`. A required child is `Annotated[ChildT, Child("leaves")]`, an optional one `Annotated[ChildT | None, Child(".", optional=True)]`.
- An optional child whose file is absent is `None`. A required child whose file is absent is an error. A child field takes no key in its parent's file; a YAML key for it is an error.
- A list file is a closing of `GenericItemCollectionDeclaration[ItemT]` with its own `FILE`. Each name in the list is an item, read at `<name>/` from the item type's `FILE`. A listed name whose directory or file is absent is a missing required child. A directory the list does not name is not checked.
- Where a child type differs per module, the declaration is an open frame with the child type as its parameter, closed per module (0033).
- Locations and kinds come only from the types. Nothing is derived from a name or from whether a file exists.
- `load(type, directory)` reads the type's file at `directory`, or no file when it has none, and every child below. `validate(type, data, directory)` validates data in memory at `directory` and reads its children there.
- Reading starts at nine places: the base module (`isa/`), what each of the six extensions adds in its directory (`isa/extensions/<name>/`, without its `extension.yaml`), the ELF ABI (`elf/`) and the C ABI (`c/abi/`). Together they read each of the 877 YAML files once.
- The base `extensions` list, `isa/extensions/extension.yaml`, is a `GenericItemCollectionDeclaration[ExtensionDeclaration]`. It reads each `isa/extensions/<name>/extension.yaml` as an item. The base never reads what an extension adds; code that uses both imports the extension's package.
- An extension with an engine has its own declaration type. WAIT has no engine; it uses the base's `ExtensionModuleDeclaration`, whose only child is `instructions/` of the base type.
- A file-less extension declaration made of base types only (an extension's `event/`, `event/<class>/`, `registers/`, `registers/<group>/`) is in the base engine once, and several extensions use it. One that holds an extension's own type (CFI's `event/` with its frame fragment, FP's registers) is in that extension's engine.
- Every file that fails is collected. When the reading ends, a `DeclarationLoadError` is raised: an `ExceptionGroup` of `ValidationError`s, one per file, each noted with the file's path. A file that is not YAML, or whose root has the wrong shape, has nothing below it read; a list file's item names are then unknown. No directory is searched.
- A child field is read by its own validator. `load` puts the current directory and the list of errors into the validation context. The child field's validator reads the child's file, validates it with a new context, adds its errors to the list and goes on. This is the means of 0042 and 0044: a change of the context that the pydantic documentation does not show, so a pydantic version change may break it. A spike outside the repository confirmed with pydantic 2.12.5 that children are read, a broken child file's errors are collected, an absent optional file gives `None`, and a child value written as a YAML key is rejected.
- A file's same-file name checks (0042) use that file's context only.

Decided by the user: a declaration is the AST of one file; it has its own file name, or none; its children are fields that state their declaration type, their relative directory, and whether they are required or optional; an absent optional file means no child; list items sit at `<name>/`; locations and kinds are never derived from names or from whether a file exists; every broken file is collected and reported at once; the base `extensions` list reads each `extension.yaml` as an item, and the extension declarations are what each extension adds in its directory (a change the user made on 2026-12-06 while designing step 3); WAIT has no engine.

The builder's calls, which the user approved with the design: child fields are read by their validator through the validation context; the `FILE` constant is on `DirectoryDeclaration`; the errors are bundled in an `ExceptionGroup` (`DeclarationLoadError`); `load(type, directory)` and `validate(type, data, directory)`; the file-less extension declarations are split between the base and the extension engines; a file that fails to parse has nothing below it read; a list naming a missing directory is an error, and there is no check for stray directories.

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

Files that exist in some directories only, an extension group's `group.yaml` and an event's `error_code.yaml` (the user chose C):

| Criterion | A. Write in the YAML whether a file is a fragment | B. Judge by whether the file exists | C. An optional child |
|---|---|---|---|
| YAML | Changed; the freeze would be lifted | Unchanged | Unchanged |
| A kind judged by a file's presence | No | Yes | No; an absent file means only that there is no child |

The type of an extension's declaration (the user chose D):

| Criterion | A. The base `extensions` list chooses it by a directory-name-to-package rule | B. The base list chooses it by a table in an assembly package | C. The base list chooses it by entry points | D. No choice: each extension's declaration is a starting point of its own |
|---|---|---|---|---|
| What gives the type | The extension's directory name | The table | Packaging metadata | The code that reads the extension, which imports its package |
| A type from a name | Yes | Not recorded | Not recorded | No |

Broken files (the user chose B):

| Criterion | A. Stop at the first error | B. Collect every file's errors and report them at once |
|---|---|---|
| Reported in one run | The first failed file | Every failed file, except below a file that fails to parse |

Where the children are held (the user chose B):

| Criterion | A. A structure outside the declaration: the declaration and its list of children | B. Fields of the declaration |
|---|---|---|
| Static types of the children | Lost | Kept; mypy and pyright see each child field's type |
| Agrees with "a declaration holds its children optionally" (the user) | No | Yes |

## Consequences

- `engine/tests/specification_tree.py` reads from the nine starting points and checks that each of the 877 YAML files is read exactly once.
- Checks that need another file (references, `flags`, `table`, C types, D13, merging an extension) are still the next step (0035). The node tree is step 3.
- A directory that no list names is not reported.
- `ExtensionDeclaration` keeps `description` and `depends` and has no children. The import contracts in `tools/` read every `extension.yaml` with it.
- The builder made these calls while building, and the user has not confirmed them yet:
  - The event's own `error_code.yaml` child is named `own_error_code`, because `error_code` is already the YAML key for a `!ref`.
  - The FP and VECTOR extension `module.py` files are in `.jscpd.json` `ignore`. Their runs of child fields match as text, but 4 of the 7 types differ, and a shared parent would group them by shape.
  - `bedrock.declaration.main` imports `DirectoryDeclaration` under `TYPE_CHECKING`, to break the import cycle with `bedrock.declaration.directory`.
  - `bedrock.declaration.item_collection` keeps a private `_Item` mark beside `GenericItemCollectionDeclaration`.
  - The open frames of the control register and event class lists are bound by `DirectoryDeclaration`, because their items share no open frame.
