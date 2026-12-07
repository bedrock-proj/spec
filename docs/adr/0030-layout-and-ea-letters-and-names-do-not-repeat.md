# 0030. Layout and EA form letters and names do not repeat

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commits 3227cfe8d, 6445721a2

## Context

No step 2 rule said that a layout's pattern letters are its field letters. Of 59 layouts, all have pattern letters equal to field letters. The design the user approved puts distinct field letters in the same layout row; its basis is the inventory's `letter`, a letter in the pattern ("글자(pattern 안)").

After the first rule was decided, a reviewer pointed out two more gaps. A layout's field `name` may repeat, while D14 (`frame`, `next_table`) and D22 (`root_level`) look layout fields up by name. An EA form's field `letter` may repeat, while the variant check (0028) compares sets, so two fields with one letter passed. Of 73 EA forms, none repeats a field letter.

## Decision

- A layout's pattern letters are its field letters, its field letters differ, and its field names differ: step 2 checks them at the layout.
- An EA form's field letters differ: step 2 checks them at the EA form.

The current YAML passes all of them.

Decided by the user: the layout letters (pattern letters = field letters, and distinct field letters, in the design's layout row) on the builder's recommendation ("ㄱㄱ"), the layout names and the EA letters on the reviewer's finding ("둘 다 넣음").

## Options considered

Only adding each rule or leaving it out was considered.

| Rule | Left out, this passes | Added, the cost |
|---|---|---|
| Layout pattern letters = field letters | A field missing from the pattern, or a letter with no field | One step 2 check on the layout; it reads each field's `letter` |
| Layout field names differ | Two fields of one name, where D14 and D22 look a field up by name | In the same check; it also reads each field's `name` |
| EA form field letters differ | Two fields with one letter | In the EA form's step 2 check |

## Consequences

- The layout check reads the fields' `letter` and `name`; every layout field record has both, the linear address field (0036) included.
