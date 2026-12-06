# 0028. D26: Accuracy contract values are LaTeX math

Status: Accepted
Date: 2026-12-06
Source: Inventory D26 and its application notes; conversation of 2026-12-06 (session 7c7c439f, messages 3162–3420)

## Context

In FPTRANSA's `accuracy_contract`, `reference`, `domain`, `special_values` and `notes` are LaTeX sentences with `$…$`, and `notation` (`\arccos({x})`) is LaTeX math with `{x}` placeholders. The values of `anchors`' `source` and `result` and of `properties`' `over` and `range` were words such as `'+inf'`, `'[0, pi]'` and `'sqrt(2)/2'`; the built document shows them as math (`[0, π]`). In LaTeX math, `pi` and `inf` print as italic letters, not π and ∞, so the old renderer had replaced these words. 53 of the 141 values use `pi`, `inf` or `sqrt`.

## Decision

`anchors`' `source` and `result` and `properties`' `over` and `range` are LaTeX math written without `$`, like `notation`. The words the renderer replaced become LaTeX: `inf` to `\infty`, `pi` to `\pi`, `sqrt(2)` to `\sqrt{2}`. 53 places.

Decided by the user, who first said the accuracy contract is LaTeX and pointed to the built document, then said to change the values to LaTeX.

## Options considered

| Criterion | Change the values to LaTeX | Keep the notation, with a type of its own |
|---|---|---|
| YAML | 53 places | None |
| Type | The LaTeX type | A type for this notation |

No further costs were recorded.

## Consequences

- Applied to the YAML on 2026-12-06 in 19 FPTRANSA instructions. Reversing the change gives the old values; other keys are unchanged. Every `source`, `result`, `over` and `range` value passes pylatexenc's strict parse. Both parsers read the same values.
- Every text place of `accuracy_contract` reads as LaTeX.
