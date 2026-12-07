# 0083. A data format is the shape of a value that moves between places

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (what goes into `data_formats`)

## Context

`isa/data_formats/` held one format, SEGMENT, and FP's held one, CLASS_BITMAP (0082). The floating-point formats were the words `binary16`, `binary32` and `binary64` on FP's size entries; their fields, which the data formats chapter describes and which its `formats` and `format_fields` fragments show, were in no data. Without a rule, a format was defined where it was first used, and the directory did not show the formats a reader looks for.

## Decision

- A data format is the shape of a value, with named fields, that the ISA moves between places: registers, memory, operands, vector elements. It is in `data_formats/` (the base's or an extension's), whoever uses it and however many places use it.
- A layout of one place's own bits stays with that place: a register's own layout, a record slot, an event's error code (written only to the frame's `ERROR_CODE` slot), a cpuid index, a trigger slot, a page table descriptor and the linear address.
- A value without fields, such as an integer, is not a data format; the size table gives it.
- Applied: SEGMENT (segment registers, segment control registers, and values that LJMP, LCALL and POP move through memory) and CLASS_BITMAP (FCLASS's result in a register, VFCLASS's in an element) stay. FP gains `BINARY16`, `BINARY32` and `BINARY64`, each a layout of `S`, `E` and `T`, from the most significant bit, with the field descriptions the chapter uses. FP's size entries name them with `format: !ref isa/extensions/FP/data_formats/BINARY32`; the word enum is gone, and the widths `w` and `t` come from the layouts.
- The base gains `EVENT_CODE` (an event's class and selector, written to the event frame and to `UINFO`) and `CPUID_SELECTOR` (the class, leaf and index that CPUID reads from a register) (0085).
- The YAML was reopened for this change. The new titles and descriptions use the chapter's words.

Decided by the user: a rule for what goes into `data_formats` ("data_formats에 넣을 거 안 넣을 거 구분하는 기준을 둬야"), the floating-point formats visible there ("보여야 할 게 안 보이는 것처럼 느껴지니까"), and this rule (C2, "ㅇㅇ C2로 ㄱㄱ").

The builder's calls: the item names `BINARY16`, `BINARY32`, `BINARY64`; their titles and descriptions; the places the rule leaves where they are.

## Options considered

| Criterion | C1. A layout two or more places use | C2. The shape of a value that moves between places | C3. A layout some place names with `format:` |
|---|---|---|---|
| How it is decided | By counting users; a place moves when the count changes | By what the value is; the count does not matter | By the key |
| Floating-point formats | Out: each size entry names one | In | Decided by the data, not by the rule |
| Unclear cases | Page table descriptors | Few | None |
| Data changed | None | Three formats added; FP size `format` a reference | As C2, or none |

## Consequences

- The real-data test reads 889 YAML files once each.
- A new value type with fields goes into `data_formats/`, even when one place uses it first.
