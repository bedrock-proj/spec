# 0055. Declarations hold their file and their children

Status: Accepted
Date: 2026-12-06
Source: Design "2단계 다시: Declaration의 자기 파일과 자식" (working document); conversation of 2026-12-06 (session 4919038d); commits e7e492ff2, a070114d9, b153a8602, 2b8575cc6, 66e56dcbd, 152699417, 6a341001e, be14c6ceb

## Context

A declaration is the AST of one file, as a compiler's AST is what it reads from one source file. The node tree, an object tree made from these ASTs, is the next step, and it needs the ASTs joined. Until now a declaration knew no other file.

The first design of the node tree put a node layer above the declarations. It followed the directories and derived locations from names: a field name as the file name, and a directory name without its `s` as the list file name. It took the presence of a file for its kind. The user rejected locations and kinds judged by names or by a file's presence (0054).

The three top directories, `isa/`, `elf/` and `c/abi/`, have no file of their own. Some files exist in some directories only: an extension register group's `group.yaml` (new groups only), an event's `error_code.yaml` (2 events), an event class's `event.yaml` (not in `INTERRUPT` and `NMI`) and a CPUID leaf's `index.yaml` (not in `IMPLEMENTATION/DIRECTORY`). Each extension's `extension.yaml` was already read with the base type `ExtensionDeclaration`. The YAML is frozen.

## Decision

The user decided:

- A declaration is the AST of one file. It has its own file, or none. A declaration with no file holds only children: `isa/`, `elf/`, `c/abi/`, `isa/event/`, `isa/registers/`, an extension's directory and others.
- The same file name can be different types in different directories: `isa/registers/GENERAL/register.yaml` is a list, `isa/registers/GENERAL/R{n}/register.yaml` a register. The child field above it says which.
- A child is a field. Its type is the child's declaration type, `X` when the child is required and `X | None` when it is optional. A mark on the field gives the child's directory, relative to the parent's (`.` for the same one). The file is the child type's own file.
- An optional child whose file is absent is `None`. A required child whose file is absent is an error. A child field takes no key in its parent's file; a YAML key for it is an error.
- A list file holds its items: each name in the list is an item, read at `<name>/` from the item type's file. The names come from the list's data. Each kind of list file is one class, which closes one open frame with its item type.
- Locations and kinds come only from the types. Nothing is derived from a name or from whether a file exists.
- Reading starts at nine places: the base module (`isa/`), what each of the six extensions adds in its directory (`isa/extensions/<name>/`, without its `extension.yaml`), the ELF ABI (`elf/`) and the C ABI (`c/abi/`). Together they read each of the 877 YAML files once.
- The base `extensions` list, `isa/extensions/extension.yaml`, holds each `isa/extensions/<name>/extension.yaml` as an item, read with the base type `ExtensionDeclaration`. The base never reads what an extension adds; code that uses both imports the extension's package. The user made this change on 2026-12-06 while designing step 3.
- An extension with an engine has its own declaration type. WAIT has no engine; it uses the base's `ModuleExtensionDeclaration`, whose only child is `instructions/` of the base type.
- Every file that fails is collected, and all are reported at once.
- A file's same-file name checks (0042) use that file's context only.

The builder's calls, which the user approved with the design:

- Every declaration read at a directory is a `DirectoryDeclaration`. Its class constant `FILE` is its own file, or `None`. `load` takes this parent, so the parent has an is-a and code that uses it.
- `load(type, directory)` reads the type's file at `directory`, or no file when it has none, and every child below. `validate(type, data, directory)` validates data in memory at `directory` and reads its children there.
- The collected errors are raised as one `DeclarationLoadError`, an `ExceptionGroup` of `ValidationError`s, one per file, each noted with the file's path.
- A file that is not YAML, or whose root has the wrong shape, has nothing below it read; a list file's item names are then unknown. No directory is searched.
- A listed name whose directory or file is absent is a missing required child. A directory the list does not name is not checked: finding one would mean searching the directory and telling it from the other child directories there.
- A file-less extension declaration made of base types only (an extension's `event/`, `event/<class>/`, `registers/`, `registers/<group>/`) is in the base engine once, and several extensions use it. One that holds an extension's own type (CFI's `event/` with its frame fragment, FP's registers) is in that extension's engine.
- A child field is read by its own validator. `load` puts the current directory and the list of errors into the validation context. The child field's validator reads the child's file, validates it with a new context, adds its errors to the list and goes on. This is the means of 0042 and 0044: a change of the context that the pydantic documentation does not show, so a pydantic version change may break it. A spike outside the repository confirmed with pydantic 2.12.5 that children are read, a broken child file's errors are collected, an absent optional file gives `None`, and a child value written as a YAML key is rejected.

Where a child type differs per module, the declaration is an open frame with the child type as its parameter, closed per module: the rule of 0033, which the user decided.

Decided by the user; the builder's calls are listed above.

After the final review, the builder recommended and the user decided, on 2026-12-06 ("ㄱㄱ"), two changes. The list of names has no parent of its own: `GenericItemCollectionDeclaration` is a `DirectoryDeclaration` that holds `names` and `items`, because the parent had one child and no code used it. A declaration is named by its context (the package its file is in), its file name and its supertype suffix, so `RegisterExtensionDirectoryDeclaration` and `ModuleExtensionDeclaration` are in `register.extension_directory` and `module.extension`.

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

- `tools/tests/specification_tree.py` reads from the nine starting points and checks that each of the 877 YAML files is read exactly once.
- Checks that need another file (references, `flags`, `table`, C types, D13, merging an extension) are still the next step (0035). The node tree is step 3.
- A directory that no list names is not reported.
- `ExtensionDeclaration` keeps `description` and `depends` and has no children. The import contracts in `tools/` read every `extension.yaml` with it.
- The builder made these calls while building, and the user confirmed them on 2026-12-06 after the final review:
  - The event's own `error_code.yaml` child is named `own_error_code`, because `error_code` is already the YAML key for a `!ref`.
  - The FP and VECTOR extension `module.py` files are in `.jscpd.json` `ignore`. Their runs of child fields match as text, but 4 of the 7 types differ, and a shared parent would group them by shape.
  - `bedrock.declaration.main` imports `DirectoryDeclaration` under `TYPE_CHECKING`, to break the import cycle with `bedrock.declaration.directory`.
  - A child field is written `Annotated[ChildT, Child("leaves")]`, and an optional one `Annotated[ChildT | None, Child(".", optional=True)]`, with the mark `Child` in `bedrock.declaration.child`.
  - The open frame of the list files is `GenericItemCollectionDeclaration[ItemT]` in `bedrock.declaration.item_collection`; the base `extensions` list is `ExtensionCollectionDeclaration`, which closes `GenericItemCollectionDeclaration[ExtensionDeclaration]`.
  - `bedrock.declaration.item_collection` keeps a private `_Item` mark beside `GenericItemCollectionDeclaration`.
  - The open frames of the control register and event class lists are bound by `DirectoryDeclaration`, because their items share no open frame.
