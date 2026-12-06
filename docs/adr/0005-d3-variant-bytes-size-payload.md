# 0005. D3: `variants[].bytes` sets the byte count of the payload item of the same key

Status: Accepted
Date: 2026-12-06
Source: Inventory D3; conversation of 2026-12-06 (session 6e17efab, messages 753–782)

## Context

An instruction form's variant could carry `bytes: {src: 2}`. All 64 such places used keys that matched the form's `payload` keys.

## Decision

`variants[].bytes` gives, for each key, the byte count of the payload item with that key.

Decided by the user, who stated what `bytes` means.

## Options considered

Not recorded. The user stated the meaning; no alternatives were laid out.

## Consequences

- D1 (0003) removed variants from instruction forms, and D4 (0006) put the byte count inside the payload item (`bytes: 2`). After those, no instruction form has `variants[].bytes`; EA variants have `descriptor_bytes`, not `bytes`.
