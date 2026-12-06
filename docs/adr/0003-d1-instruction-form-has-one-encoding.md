# 0003. D1: An instruction form has one encoding

Status: Accepted
Date: 2026-12-06
Source: Inventory D1 and its application notes; conversation of 2026-12-06 (session 6e17efab, messages 782–824)

## Context

An instruction form held a list of `variants`, each with its own bit string, sharing one field list; `variants[].bytes` gave the byte count of a payload item by its key. Of 778 instruction forms, 13 had more than one variant (11 with two, 2 with three), and in all 13 the variants differed only in `bytes`, the payload width (for example ADD's 2- and 4-byte immediate, the 2- and 4-byte targets of JMP, Jcc, CALLcc and FCALL). Of 73 EA forms, the three `EXT` forms of EA, FEA and VEA had four variants each, differing only in `descriptor_bytes`. Decision U-084 made EXT one form with a descriptor byte count and displacement width per variant; `isa/ea/EA/EXT` is referred to from 10 places in TeX and from ELF relocation `places`.

## Decision

An instruction form has no variants: one form, one encoding. Each variant of the 13 forms becomes a form of its own. EA forms keep their variants (EXT stays one form, U-084).

Decided by the user, who first suggested dropping variants altogether and then limited it to instruction forms.

## Options considered

| Criterion | Instruction forms only | Instruction and EA forms |
|---|---|---|
| Forms | 13 instruction forms become 28; fields, payload and syntax are written again for each | Also the three EXT forms become four each |
| `bytes` | No longer points at a payload item by key; becomes a property of the payload item (D4) | Same |
| Fields a variant does not use (EA EXT, 43 places) | Remain in EA | Disappear |
| U-084 | Kept | Reversed; references to `isa/ea/EA/EXT` (10 in TeX, ELF relocation `places`) renamed |

## Consequences

- Applied to the YAML on 2026-12-06: instruction forms went from 778 to 793 (with D4–D8, 456 files changed in all). A comparison of the YAML before and after, normalized by two independent pieces of code, found no difference; PyYAML (YAML 1.1) and ruamel (YAML 1.2) read the same values from every changed file.
- An EA form's field may be used by only some of its variants; the letter check for EA forms is per form, not per variant (0042).
- Amended by 0043: EXT is split into EXT and EXTDISP, and each EA variant encodes every field of its form; the line above no longer holds.
