# 0011. D10: Flag names are fields of the register with that role

Status: Accepted
Date: 2026-12-06
Source: Inventory D10; conversation of 2026-12-06 (session 6e17efab, messages 1526–1538)

## Context

The keys of `flags.write` (Z, N, C, V) occur in 136 places and `flags.read` lists in 10; the keys of `fflags.write` (NV, DZ, OF, UF, NX) in 289 and `fflags.read` in 10. The names are fields of the layouts of `isa/registers/STATE/FLAGS` and `FFLAGS`; TeX refers to them by full path (`isa/registers/STATE/FLAGS#Z`, 395 places). Descending from the instruction's root does not reach them. FLAGS has `role: flags` and FFLAGS `role: fflags`; seven registers have a `role`, all different. `flags.read.condition` (7 places) is an operand and resolves by D7.

## Decision

The names in `flags.*` are fields of the layout of the register whose `role` is `flags`; the names in `fflags.*` of the register whose `role` is `fflags`. `role` exists for this lookup. Step 3 checks that exactly one register has that role.

Decided by the user, who said the role was added for exactly this (option 1).

## Options considered

| Criterion | 1. Find by role | 2. The schema holds the path | 3. Full paths in the YAML |
|---|---|---|---|
| YAML | None | None | About 445 places (`Z` becomes `isa/registers/STATE/FLAGS#Z`); reopens the instruction root |
| Schema | "A field of the register with `role: flags`"; knows no path | "A field of `isa/registers/STATE/FLAGS`"; a data path in engine code | An ordinary reference |
| Checks | Exactly one register has the role | The path exists | Nothing more |
| If FLAGS moves or is renamed | Still works | The engine changes | 445 YAML places change |
| Earlier precedent | D2 first found `size` by a property (`kind: size`) | None | The shape TeX references use |

## Consequences

- The lookup crosses files (instruction to register); it is outside the same-file checks (0040, 0041).
- Step 3 checks that no two registers of all modules share a role, and that every name in an instruction's `flags` is a field of the layout of the one register whose role is `flags`. FP, FPTRANSA and VECTORFP check the names in `fflags` the same way against the register whose role is `fflags`.
- FP's register role `fflags` belongs to FP (0037).
