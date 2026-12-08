# 0085. A list names the field its items' codes go into

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (the codes left in step 2)

## Context

Four kinds of number code had no width in the data (0084): an event class's `value` and an event's `selector`, a CPUID class's `value`, a leaf's `leaf` and an index's `indices`, a frame type's `code`, and a page table descriptor's `selector`. The event code splits into class 8 bits and selector 24 bits only in the events chapter's figure; the CPUID query selector's class 32, leaf 16 and index 16 bits were constants of the deleted Python engine, and the chapter's `\BedrockFragment{isa/cpuid}{selector}` had no source. The event code goes into the event frame's `EVENT_CODE` and into `UINFO`; the query selector goes into a register that CPUID reads.

## Decision

- Two data formats are added (0083): `isa/data_formats/EVENT_CODE` (`CLASS` 8, `SELECTOR` 24) and `isa/data_formats/CPUID_SELECTOR` (`CLASS` 32, `LEAF` 16, `INDEX` 16). Their descriptions use the chapters' words and those of the deleted engine.
- A list file whose items carry a number code becomes a record (0080): `field`, a reference to the layout field the codes go into, and the names under a key.
  - `isa/event/class.yaml`: `field: !ref isa/data_formats/EVENT_CODE#CLASS`, `classes`.
  - `isa/event/EXCEPTION/event.yaml`: `field: !ref isa/data_formats/EVENT_CODE#SELECTOR`, `events`.
  - `isa/cpuid/class.yaml`: `#CLASS`, `classes`; each class's `leaf.yaml`: `#LEAF`, `leaves`; each leaf's `index.yaml`: `#INDEX`, `indices` (of `CPUID_SELECTOR`).
  - `isa/event/frame_types/frame_type.yaml`: `field: !ref isa/event/frame#FRAME_CONTROL.FRAME_TYPE`, `frame_types`. A frame type code goes only into the frame, so it is not a data format.
- An extension's list of the same name holds the names only, as CFI's control registers do (0079): the event classes and events of FP, VECTOR and CFI, and the CPUID indices of FP and VECTOR.
- An item keeps its key: `value`, `selector`, `leaf`, `code`. An index's `indices` becomes `index`, so the word `indices` names only the list.
- A page table descriptor's `selector` goes into the field of its own layout whose kind is `selector`; nothing is added.
- The last stage of step 3 checks that each code fits in the field its list names.
- The root node `isa` checks that its frame's `event_code` field is as wide as the format whose field its event class list names (`isa/data_formats/EVENT_CODE`, 32 bits): the frame (`isa/event/frame`) and the class list (`isa/event/class.yaml`) are both children of its declaration, and no node is built at `isa/event` ("루트 isa 노드가 자기 자식으로 검사", 2026-12-08). UINFO's `EVENT_CODE` field names no format and is not checked.
- Engine: `event::classes::Classes`, `event::class::events::Events`, `event::frame_types::FrameTypes`, `cpuid::classes::Classes`, `cpuid::class::leaves::Leaves`, `cpuid::class::leaf::indices::Indices`, each `{field: LayoutField<…>, <names>: DirectoryCollection<…>}`, read as a child part.

Decided by the user: the field named by each list, not one declaration at the top, so that a code's field can be read from its list ("index.yaml에 index 필드 leaf.yaml에 leaf 필드 이렇게 해야지 그래야 어느 필드에 대한 인코딩인지 알 수가 있지"); the three CPUID widths in one layout ("세 개 묶어서 BitLayout 선언을 하나 하는 게 맞아 보이는데"), and the event code likewise; the list naming the field itself (①); the whole shape ("ㄱㄱ").

The builder's calls: the format names and their descriptions; the frame type pointing at the frame's field; the descriptor's own field; the key `index`; the type names; the frame's and `UINFO`'s `EVENT_CODE` fields left as 32-bit fields, not pointing at the format.

## Options considered

Where a number code's width is declared:

| Criterion | One `fields` at the top (`isa/cpuid/class.yaml`) | `fields` beside each list | A data format, and each list names its field |
|---|---|---|---|
| A code's field, read from | Two or three levels up | Its list | Its list |
| Each width written | Once | Leaf 16 three times, index 16 nine times | Once |
| The chapters' selector and event code figures | No source | No source | The format |

How a list names the field:

| Criterion | ① The list names the field | ② The list names the format, and each item keys its code by field |
|---|---|---|
| An item | `leaf: 1` | `encoding: {LEAF: 1}` |
| A code under the wrong field | Cannot be written | Possible; checked in step 3 |
| Engine | A reference to a layout field | A reference to a format, and a rule that looks the key up in it |

How the width of the frame's event code is checked against `EVENT_CODE` (the user chose A, 2026-12-08):

| Criterion | A. The root node `isa`, through its declaration's frame and class list | B. A new node at `isa/event` holding the event children | C. The field names its format by reference | D. No check |
|---|---|---|---|---|
| YAML | Unchanged | Unchanged, or one file for the new node | A key on the frame's and UINFO's `EVENT_CODE` fields | Unchanged |
| Checked | The frame's field | The frame's field | The frame's and UINFO's fields | Nothing |
| Engine | A check in the root node | A declaration type and node; FP, VECTOR and CFI module types change | A key on the layout field type and a check | Nothing |


## Consequences

- The real-data test reads 891 YAML files once each.
- 16 list files of the base became records with `field`, 8 of the extensions records of names only; 19 index items changed `indices` to `index`, and two formats were added.
