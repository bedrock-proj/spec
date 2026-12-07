# 0011. D10: Flag names are fields of the register the module names for them

Status: Accepted
Date: 2026-12-06
Source: Inventory D10; conversation of 2026-12-06 (session 6e17efab, messages 1526–1538); conversation of 2026-12-07 (the register role moved to the module)

## Context

The keys of `flags.write` (Z, N, C, V) occur in 136 places and `flags.read` lists in 10; the keys of `fflags.write` (NV, DZ, OF, UF, NX) in 289 and `fflags.read` in 10. The names are fields of the layouts of `isa/registers/STATE/FLAGS` and `FFLAGS`; TeX refers to them by full path (`isa/registers/STATE/FLAGS#Z`, 395 places). Descending from the instruction's root does not reach them. `flags.read.condition` (7 places) is an operand and resolves by D7.

Seven registers had a `role` word, all different; only `flags` and `fflags` were looked up, the other five (`code_segment`, `data_segment`, `stack_segment`, `program_counter`, `stack_pointer`) by nothing. `fflags` is FP's word (0037), so the base's register type took its `role` as a type parameter, and the base's register group with it, for FP's one register.

## Decision

- A register says nothing of what it is for. Each module's `registers/role.yaml` names the registers code finds by what they do: the base's `flags: !ref isa/registers/STATE/FLAGS`, FP's `fflags: !ref isa/extensions/FP/registers/STATE/FFLAGS`. Each is a record of the module (`isa::Role`, `fp::Role`), read as the module root's field `register_role`.
- The names in `flags.*` are fields of the layout of the register the base's `flags` names; the names in `fflags.*` of the register FP's `fflags` names.
- The five roles nothing looked up are gone.

Decided by the user: find the register by its role, not by a path in the engine or the YAML (option 1, 2026-12-06: the role was added for exactly this); take the role off the register and name the register from the module instead ("거기서 role을 빼고 그 대신으로 넣자는 얘기잖아"), only for the two in use ("지금 사용도 FLAGS랑 FFLAGS밖에 안 되고 있지 않음?"), in `registers/role.yaml` (2026-12-07).

## Options considered

| Criterion | 1. A `role` word on the register | 1'. The module names the register | 2. The schema holds the path | 3. Full paths in the YAML |
|---|---|---|---|---|
| YAML | None | `role:` off 7 registers; one line in each of two new files | None | About 445 places (`Z` becomes `isa/registers/STATE/FLAGS#Z`); reopens the instruction root |
| Schema | "A field of the register with `role: flags`"; knows no path | "A field of the register `flags` names"; knows no path | "A field of `isa/registers/STATE/FLAGS`"; a data path in engine code | An ordinary reference |
| Types | The register and its group take the role word as a parameter, for FP's `fflags` | No parameter; each module's own record | No parameter | No parameter |
| Checks | Exactly one register has the role | None: a record field names one register | The path exists | Nothing more |
| If FLAGS moves or is renamed | Still works | One line changes | The engine changes | 445 YAML places change |

## Consequences

- The lookup crosses files (instruction to register); it is outside the same-file checks (0040, 0041).
- Step 3 checks that every name in an instruction's `flags` is a field of the layout of the register the base's `flags` names. FP, FPTRANSA and VECTORFP check the names in `fflags` the same way against the register FP's `fflags` names.
- FP's `fflags` belongs to FP (0037); the base's register types take no parameter for it.
