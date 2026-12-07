# 0016. D15: Helper C types stay strings and resolve by name

Status: Accepted
Date: 2026-12-06
Source: Inventory D15; conversation of 2026-12-06 (session 828cb3c3, messages 634–657)

## Context

The C ABI helpers write their `parameters` and `returns` as C type strings (`returns: "__int128"`, `parameters: ["__int128", "int"]`). The 13 type strings used are all exactly a `name` in `c/abi/types.yaml`; none matches only an alias. No other YAML uses these names as values, and no TeX refers to `c/abi/types#...`.

## Decision

`parameters` and `returns` stay C type strings in the YAML. Step 3 looks each string up among the `name`s of `c/abi/types`, joins it to that type, and reports an error when it is missing. The strings keep their C spelling.

Decided by the user: the strings go outside as they are and no new path names are made; then option 1 of the follow-up (keep the strings and check them against `types`).

## Options considered

| Criterion | 1. A reference whose lookup the schema fixes | 2. Text | 3. Full paths in the YAML |
|---|---|---|---|
| YAML | None | None | About 140 strings (`c/abi/types#unsigned __int128`), with spaces in paths |
| Schema | "A name or alias in `c/abi/types`"; a data path in the engine | Text | An ordinary reference |
| Checks | Every string is in `types` | Nothing | The path resolves |
| Known on a helper | Size, alignment and `return_class` of each argument | Only the C spelling | As 1 |
| A typo | Caught | Not caught | Caught |
| Freeze | Kept | Kept | Reopens the helpers |

The user ruled out option 3 (no new names); the follow-up asked between 2 and 1 with the YAML unchanged either way.

## Consequences

- The helper's places name their base: `#[yaml(key = "returns", base = "c/abi/types")]`, and the same on `parameters` (0061). Each string is read as a name under `c/abi/types`.
- The lookup crosses files and is outside the same-file checks (0040). Step 3 checks that every C type a helper returns or takes is the `name` of a type in `c/abi/types`, not an alias.
