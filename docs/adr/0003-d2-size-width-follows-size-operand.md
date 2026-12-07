# 0003. D2: `width: size` follows the form's size operand

Status: Accepted
Date: 2026-12-06
Source: Inventory D2; conversation of 2026-12-06 (session 6e17efab, messages 741–962)

## Context

`width` held `size` in 1,107 places and the operand names `dst`, `src` and `expected` in 5 (for example CMPXCHGP's `width: expected`: the width of operand `expected`). `size` was not in the instruction's root `operands`; it was an item of the form with `kind: size`, in `fields` (encoded) or in `fixed` (fixed to one size). 635 forms had such an item, always named `size`.

## Decision

`width: size` follows the item of the same form whose kind is `size`, in `fields` or in `fixed`.

Decided by the user, who stated what `width: size` means; finding it in `fixed` too was also the user's correction.

As first written, the item was found by its kind, not by its name. D7 (0008) made `size` an operand defined in the root `operands`, and from then on `width: size` and `{size}` find it by name like any other operand.

## Options considered

Not recorded. The user stated the meaning; no alternatives were laid out.

## Consequences

- With D7, the lookup is the same as for every other operand name: the form's `operands`, then the root `operands` (0059).
