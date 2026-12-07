# 0082. The memory tables and the data formats have directories of their own

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (moving the files)

## Context

`isa/memory_order.yaml` and `isa/page_table.yaml` sat at the root of `isa/`. The shared formats that registers name with `format` (0072) were under `isa/registers/formats/`, and FP's under `isa/extensions/FP/registers/formats/`, though a format is a shape of data that registers use, not a register.

## Decision

- `memory_order.yaml` and `page_table.yaml` are in `isa/memory/`. Their paths are `isa/memory/memory_order` and `isa/memory/page_table`.
- The formats are in `isa/data_formats/` (`isa/data_formats/SEGMENT`), and FP's in `isa/extensions/FP/data_formats/` (`isa/extensions/FP/data_formats/CLASS_BITMAP`), each with its list file `format.yaml`.
- The module's children follow: `memory_order` and `page_table` in `memory`, `data_formats` in `data_formats`. The Rust modules follow the data: `declaration::memory::{memory_order, page_table}` and `declaration::data_format`.
- The 184 references in YAML and TeX, and FP's 2, name the new paths. No sentence changed.

Decided by the user: the moves of `memory_order.yaml`, `page_table.yaml` and the base formats, and finishing them ("마무리").

The builder's calls: FP's formats moved the same way, since an extension has the base's shape (0044); the field `data_formats` and the Rust module names.

## Options considered

Not recorded.

## Consequences

- The real-data test reads every YAML file once.
