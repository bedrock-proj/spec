# 0081. The engine reads the YAML, and LaTeX reads the TeX files

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (how the TeX files are managed)

## Context

The documents have three kinds of LaTeX. YAML values of type `text::Latex` hold only mathematics (`\mathtt`, `\infty`, `\pi`, `\le`, …); no YAML value uses a `\Bedrock…` command or a label. Item prose beside the YAML (`instruction.tex` for each of 383 instructions, `register.tex`, `index.tex`, `leaf.tex`, `error_code.tex`, `code_model.tex`, `group.tex`) uses `\BedrockRef` and refers to chapters and sections by label: `instruction.tex` alone has 4294 `\nameref`, to `bedrock-chapter:…` (2259) and `bedrock-section:…` (2035). The chapters define those labels (40 chapters, 236 sections), list their order in `chapters.tex` with `\BedrockChapter{name}`, and use `\BedrockRef` and `\BedrockFragment`. An extension's sections for a chapter are in `isa/extensions/<X>/chapters/<chapter>.tex`. The deleted Python generator found chapters and extension sections by name; the Rust engine reads no TeX, and no record said how the TeX files are managed.

## Decision

- The engine reads the YAML only. Every `.tex` file belongs to the document, and LaTeX reads it.
- The TeX gives the document's order from start to end. Each document has one root, `document.tex` (`isa/document.tex`, `elf/document.tex`, `c/abi/document.tex`), which names each chapter in order by path: `\BedrockChapter{chapters/}{<name>}`.
- Each extension declares where its TeX joins the document, in `isa/extensions/<X>/chapters.tex`: `\BedrockSection{<chapter>}{<path>}` for the sections it adds to a chapter of the base, `\BedrockNewChapter{<path>}` for a chapter it adds, and `\BedrockTerms{terms}` for its terms. The root does not name an extension's files.
- The root reads a list of the extensions in order (`\BedrockExtension{extensions/<X>/}`, one line each), which reads each extension's `chapters.tex` in the preamble. The document back end writes this list from the extensions' YAML, after the front end is complete.
- `\BedrockChapter` inputs the chapter and then the sections the extensions add to it, in the order of the list. The ISA root puts the chapters the extensions add after `field_index`, in the appendix (`\BedrockExtensionChapters`). A section declared for a chapter the root does not name raises `\PackageError` at the end of the document.
- The generator writes data files only:
  - the list of extensions;
  - a table from each data path to its label and the text it shows, which `\BedrockRef` looks up as a LaTeX command;
  - a file for each fragment, which `\BedrockFragment` inputs.
- A fragment that shows an item inputs the item's own TeX file, from the directory its YAML was read in, without reading it. Data gives the order of items; the TeX gives the order of chapters.
- LaTeX resolves `\nameref` by its own labels. A generated fragment may give a table or figure a label made from its data path, so any TeX can refer to it.
- Checks: `\BedrockRef` to a path not in the table raises `\PackageError`; the build fails on an undefined reference in the LaTeX log; a TeX file that the `-recorder` list (`.fls`) does not name is unused.

Decided by the user: the YAML untouched, the TeX holding the order from start to end, and `\BedrockRef` resolved through a document back end ("yaml은 안 건들고 tex가 순서부터 쭉 알아서 가지고 처음부터 끝까지 만들고 BedrockRef로 문서 백엔드 통해서 붙이는 식"); every TeX file on the document's side, though the item prose sits beside the data, since the two need not be separable ("조금 찝찝해도 그렇게 갈까 어차피 뗄 수 있어야 하는 것도 아니고"); one root for each of the three documents; each extension declaring its own sections, after the user questioned a root that imports the chapter files inside the extensions ("확장 안의 챕터들도 임포트하는 거 같거든 이거 맞을까"); the list of extensions assembled by the document back end once the front end is complete ("정확히는 프론트엔드가 완성된 뒤에"); the root named `document.tex`. Where the generated files and the output go is not decided.

The builder's calls: the macro names; `\subimport` paths relative to the file that names them; the extensions' chapters after `field_index`, where the deleted generator put them; the generator writing a reference table and fragment files instead of rewriting the TeX; `\subimport` from the `import` package; the checks.

## Options considered

Who names an extension's sections:

| Criterion | The extension's `chapters.tex` | The root |
|---|---|---|
| The root | Names the base chapters | Names the base chapters and every extension's files |
| Adding an extension | Its own files and one line of the list | Lines in the root beside each chapter |
| A section for a chapter that is not there | `\PackageError` | Cannot happen |
| New code | Four macros and an end check | None |

How chapters and extension sections are found:

| Criterion | The TeX names them by path | The TeX lists names, a file of the same name adds an extension's section | The engine's declarations give each chapter's file |
|---|---|---|---|
| Where a location comes from | The TeX | A name (against 0042) | A declaration |
| An extension's section | Declared by the extension with its chapter's name | Added when its file name matches | Declared to name its chapter |
| A missing or unused file | LaTeX error, `.fls` | The generator's rule | The real-data test |
| New code | None | A search rule | A chapter declaration type, TeX children |

How `\BedrockRef` gets its data:

| Criterion | The generator writes a reference table and fragment files | The generator rewrites copies of the TeX |
|---|---|---|
| The TeX compiled | The sources | Copies |
| The generator | Knows no TeX syntax | Parses and rewrites TeX |
| Where an error shows | At its line, when LaTeX compiles | At its line, when the generator runs |

Who owns the item prose:

| Criterion | The document | The data (the engine reads it as a child) |
|---|---|---|
| Its 4294 `\nameref` to chapter and section labels | Resolved by LaTeX | Point from the data into the document; the engine can neither resolve nor check them |
| Read-once check | `.fls` | The real-data test |

## Consequences

- The real-data test counts YAML files only.
- `isa/chapters.tex`, `elf/chapters.tex` and `c/abi/chapters.tex` are replaced by the roots. `\BedrockChapter` takes the chapter's directory and name.
- Until the document back end writes the list of extensions and the reference table, no document builds.
- The chapters stay in each root's `chapters/` (`isa/chapters/`, `elf/chapters/`, `c/abi/chapters/`), and an extension's in `isa/extensions/<X>/chapters/`. Their file names carry no number: the root is the only place that gives their order (decided by the user: the chapter files moved beside their data moved back, "tex 옮긴 거 되돌리자", and no numbers, "번호 없이").
