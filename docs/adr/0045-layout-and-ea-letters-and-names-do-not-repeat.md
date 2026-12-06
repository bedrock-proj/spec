# 0045. Layout and EA form letters and names do not repeat

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commits 3227cfe8d, 83817f627, 6445721a2

## Context

No loader rule said that a layout's pattern letters are its field letters. Of 59 layouts, all have pattern letters equal to field letters.

After the first rule was decided, a reviewer pointed out two more gaps. A layout's field `name` may repeat, while D14 (`frame`, `next_table`) and D22 (`root_level`) look layout fields up by name. An EA form's field `letter` may repeat, while the variant check (0043) compares sets, so two fields with one letter passed. Of 73 EA forms, none repeats a field letter.

## Decision

- A layout's pattern letters are its field letters, its field letters differ, and its field names differ: the layout frame's after-validator.
- An EA form's field letters differ: the EA form's after-validator.

The current YAML passes all of them.

Decided by the user: the layout letters on the builder's recommendation ("ㄱㄱ"), the layout names and the EA letters on the reviewer's finding ("둘 다 넣음").

## Options considered

Only adding each rule or leaving it out was considered.

| Rule | Left out, this passes | Added, the cost |
|---|---|---|
| Layout pattern letters = field letters | A field missing from the pattern, or a letter with no field | One after-validator on the layout frame; the frame's field type parameter needs a bound with `letter` (0047) |
| Layout field names differ | Two fields of one name, where D14 and D22 look a field up by name | In the same after-validator; the bound also has `name` |
| EA form field letters differ | Two fields with one letter | In the EA form's after-validator |

## Consequences

- The layout check reads the fields' `letter` and `name`, which 0041's frame without a bound did not; 0047 says how the frame gets them.
- Builder's call: an instruction form's field letters differ too (the inventory's application check), in the form's after-validator.
- Builder's call: a `tbd` form (D6) skips only the comparison of its encoding letters with its field letters; its operand and duplicate checks apply.
