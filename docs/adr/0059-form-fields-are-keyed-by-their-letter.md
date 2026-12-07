# 0059. Form fields are keyed by their letter

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

An instruction form and an EA form wrote their encoding `fields` as a list of records, each with a `letter`. The instruction's root `operands` defined every operand as a map from its name to its description (D7). About six thousand places name an operand. A place that names one should have the operand's type, but the root `operands` held only text, so there was no record to be that type.

## Decision

- The `fields` of an instruction form and of an EA form are a map collection keyed by the field's letter. A letter therefore occurs once in a form. EA `address.*.field` names a field by that key (D12).
- An operand is defined in the instruction's root `operands` or in a form's `operands`, a map collection of the same records as the root's (0060). A field, `fixed` or `payload` item names an operand with `operand: <name>`.
- Names are looked up by scope. A name inside a form (`width`, `syntax` placeholders, `overlaps`, `sums`) is looked up in that form's `operands`, then in the root `operands`. A name at the instruction's root (`repcc_observes`, `flags.read.condition`, an alias's `operand`) is looked up in the root `operands` only.
- Two forms may define an operand of the same name; each form's name is its own. Nothing checks that an operand used by two forms is defined at the root.
- The YAML was reopened for this change. The 2309 fields of 753 instruction forms and the 110 fields of 72 EA forms are maps; every operand stays in the root `operands`.

Decided by the user: the field map keyed by letter, with common operands declared at the root and the others referencing them or defining their own ("필드를 MapCollection으로 바꾸면 … letter를 키로 해서 ref로 operands에 있는 애는 참조하던지 지가 만들던지"); no check of where a shared operand is defined ("굳이 검사할 필요는 없지 않을까"); the same for EA forms ("EA도 ㄱㄱ"); a form's definitions in a form `operands` map ("C: 폼 operands 맵"). The scope rules are the builder's, from that decision.

## Options considered

Where an operand is defined:

| Criterion | Root `operands` only | The first form's fields, others reference them | One form's item, others reference it | Root or the form, fields keyed by letter |
|---|---|---|---|---|
| YAML | Values become records | Form ids; descriptions move into forms | Form ids; 638 shared operands each choose a form | Fields become maps |
| Where a definition is | One place | Not in the first form for 24 instructions | A choice per shared operand | The root, or the one form that uses it |
| Root places (`repcc_observes`, `flags.read.condition`, aliases) | Name a root operand | Name an item of one form | Name an item of one form | Name a root operand |
| Letters | A field property, checked distinct | Same | Same | Map keys |

Where a form's own operand has its name:

| Criterion | A. `operand: {name, …}` in the item | C. A form `operands` map | D. No form definitions |
|---|---|---|---|
| YAML | None (no form defines one) | None | None |
| Types | A named definition record; the item's `operand` is a name or a definition | `Form.operands`, as the root's; the item's `operand` is always a name | Unchanged |
| A form's definitions for scope | The `name`s spread over its items | The form's `operands` map, as at the root | The root only |
| Two items of a form using one operand | One defines and one names it; a choice of which | Both name it | Not applicable |

## Consequences

- A field record has no `letter`; its key is the letter. 0030's check that EA field letters differ is the map's.
- The layout field list (`{pattern, fields}` with `letter`) is unchanged; form fields and layout fields are different records (0036).
