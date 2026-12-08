# 0092. Every module's declarations at one path are one declaration

Status: Accepted
Date: 2026-12-08
Source: Conversation of 2026-12-08 (session 7d0d527c, step 3 task 9)

## Context

Until now, what an extension owned was found under its node (`isa/extensions/FP/instructions/FADD`), and what it added to a base item only by the base item's path (`isa/registers/STATE/FFLAGS`); ten places said with `augments: !ref <base item>` that they add (0034). Pass 2 on the real data failed where FP's `registers/role.yaml` names its own FFLAGS by FP's path. The question was why an extension's declaration should be found by one path and the base's by another.

## Decision

The user decided:

- Finding a declaration does not depend on whether an extension declared it ("선언을 찾는 데에는 확장인지 아닌지가 중요하지 않게"). A path names what is declared; the module that declared it is kept with it ("자기 확장이 뭔지만 지가 들고 있으면 되잖아"). `isa/extensions/` holds only the list of extensions.
- An extension's directory `isa/extensions/<X>/` is no path part: its declarations are found under `isa/`, as the base's are (`isa/instructions/FADD`, `isa/registers/FLOAT`). The node `isa/extensions/<X>` is the list item, and its module is the base (0043). The YAML files stay where they are. Every `!ref isa/extensions/<X>/…` in the YAML and every node path in the TeX files loses `extensions/<X>/`.
- Declarations of several modules at one path are one declaration. FP's `size.yaml` and the base's are one table `isa/size`; FP's `registers/role.yaml` and the base's are one role record `isa/registers/role` ("충분히 합칠 수 있는 선언").
- Distinct records of one name are renamed: FP's and VECTOR's `state_records/USER` become `FP_USER` and `VECTOR_USER`, CFI's `state_records/SUPERVISOR` becomes `CFI_SUPERVISOR`.
- An extension's CPUID results are its discovery leaf in the class `EXTENSION`, which gives each advertised extension one leaf: FP's index `FEATURES` is `isa/cpuid/EXTENSION/FP/FEATURES`, VECTOR's `PARAMETERS` is `isa/cpuid/EXTENSION/VECTOR/PARAMETERS`. A leaf's number is its extension's availability bit in `isa/cpuid/EXTENSION/DIRECTORY/FEATURES` plus one (FP 1, VECTOR 3); their descriptions are "Floating-point discovery results." and "Scalable-vector discovery results." The files stay in the extension's directory: FP's are `isa/extensions/FP/cpuid/EXTENSION/leaf.yaml` (`leaves: [FP]`, an addition to the class's leaf list), `isa/extensions/FP/cpuid/EXTENSION/FP/leaf.yaml`, its `index.yaml` and its `FEATURES/`; VECTOR's alike ("EXTENSION class의 leaf로", "비트 순서+1", "제안 문장 사용").
- `augments` is gone from the YAML. CFI's frame slot names the slot it adds to with `name: FRAME_CONTROL`.
- A TeX fragment of one module's part of a merged node names the module: `\BedrockFragment[FP]{isa/instructions}{summary}`, `\BedrockFragment[FP]{isa/size}{formats}`.

The builder's calls, which the user approved ("ㄱㄱ"):

- **Reading.** A file that writes every key its type requires is read as that type; any other is read as the type's addition, which holds collections and layouts only (0071).
- **Joining.** At one path, the declarations of every module join in module order. A collection joins item by item by name, and items of one name join by this same rule. A layout's letters fill only bits the other pattern leaves `_`. Any other key is written by one module only; a second fails `Kind::Repeated` at its place.
- **Layouts.** Two layouts at one path join bit by bit: a later module's letter fills only a bit the earlier pattern leaves `_` (`Kind::Repeated` otherwise), a later module's `0` or `1` fails `Kind::PatternConstant`, and fields join by name. CFI's frame slot writes `name` and `layout`, every key a slot requires, so it is read as a slot and joins the base's `FRAME_CONTROL` this way. The joined layout keeps each module's pattern and fields in module order, whether read as a layout or an addition.
- **Which value keys are compared.** A value key is compared between two declarations of one type, by generated code. A node kind that holds declarations as trait objects of several modules' types (`dyn AnyTable`, `dyn AnyRole`, `dyn AnyInstruction`, …) compares none: telling whether two such declarations share a type needs a runtime type test, which the engine does not use (0049), and no data writes one value twice. A `name` both write is the key they join by and is not compared.
- **What must exist.** A path at which there are only additions, and no declaration read as its type, fails `Kind::NoTarget` at the first addition's place.

## Options considered

Where an extension's declarations are found (the user chose C on 2026-12-08):

| Criterion | A. Under the extension's node; additions by the base path (0043 before) | B. Both: the extension's path and the base path | C. One path for every module |
|---|---|---|---|
| Paths of one declaration | One; an addition is not found by the path of the file that writes it | Two for an addition | One |
| YAML change | None | None | 9 `augments` lines, 1 slot name, 3 renames, 980 references; 1,859 TeX paths |
| Same names of distinct declarations | None | None | Three state records, renamed |

How a file is told to be a declaration or an addition (the user chose C on 2026-12-08):

| Criterion | A. A marker key with no path | B. `augments` with the path, checked equal to its own | C. By the keys it writes; checked when joining |
|---|---|---|---|
| Written twice | No | The path | No |
| An addition missing its declaration | `NoTarget` | `NoTarget` | `NoTarget` |
| A declaration missing a required key | Fails reading | Fails reading | Read as an addition: a value key it writes fails reading, since an addition holds no values (0071); with none, `NoTarget` when no module declares that path |

## Consequences

- `Base`, `Fragment`'s `augments` and the check of each `Base` path are gone. A list item addition is keyed by its `name`, as an item is.
- 0034 is deleted. 0043, 0048 and 0071 say the current rules.
- A generator that shows one module's part of a node selects by the module a declaration keeps.

Where an extension's CPUID results stand (the user chose A on 2026-12-08):

| Criterion | A. A leaf of the class `EXTENSION` | B. Where one namespace puts them, `isa/cpuid/FEATURES` |
|---|---|---|
| Kinds at `isa/cpuid` | Classes only | Classes and an extension's indices |
| A result's class and leaf | In the tree | Not in the tree |
| Two extensions with an index `FEATURES` | Two leaves | One declaration |
| YAML change | In each extension's directory: a leaf list addition, a leaf file with a number and a description, a move one level down; 13 references, two TeX fragments | None |

