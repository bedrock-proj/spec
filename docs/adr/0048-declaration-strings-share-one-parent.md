# 0048. Declaration string types share one parent

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commits 556466ec0, 6a9383faa

## Context

`.jscpd.json` named lowercase extension paths that do not exist (`isa/extensions/cfi/…` and so on) and lacked VECTORFP, so the duplicate check read nothing in the extensions. Fixing the paths (556466ec0) revealed four clones: five `str` subclasses (`LatexString`, `LatexMathString`, `FormatString`, `AssemblyString`, `RelocationCalculationString`) each carried the same pydantic `__get_pydantic_core_schema__` hook.

## Decision

`DeclarationString(str)` in `bedrock.declaration.string` holds the hook, which reads a YAML string and passes it to `_parse`. The five types subclass it; one that checks its text overrides `_parse` only.

Decided by the user (가).

## Options considered

| Criterion | 가. One parent holding the hook | 나. `Annotated[str, AfterValidator]` | 다. The five files in jscpd `ignore` | 라. A higher jscpd `minTokens` |
|---|---|---|---|---|
| Code change | One parent; the five types subclass it | The five types become annotated aliases | Five lines in `.jscpd.json` | One number in `.jscpd.json` |
| mypy keeps the types apart | Yes | No: each is plain `str` | Yes | Yes |
| Is-a reason | Each is a YAML string read as a type of its own, and the hook is the code that uses the parent | Not needed | Not needed | Not needed |
| The next such type | Subclasses the parent | Another annotated alias | Copies the hook and is added to `ignore` | Copies the hook; clones below the new threshold pass everywhere |

## Consequences

- jscpd reads every engine directory and reports 0 clones.
