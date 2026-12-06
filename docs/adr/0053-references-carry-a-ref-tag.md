# 0053. References carry a `!ref` tag

Status: Accepted
Date: 2026-12-06
Source: Design "참조에 `!ref` 태그 붙이기" (working document); final review of step 2; conversation of 2026-12-06 (session 10ca558c)

## Context

0002 kept the YAML free of tags: the engine's schema says which values are references, and where a place takes a reference or something else, the engine tells them apart by the value's shape. The final review of step 2 found the shape test wrong at form field `width`: it took a string with `/` as a reference, but the reference grammar also accepts `isa#Q`, which has none. Reading a file alone still did not tell a reference from a name.

## Decision

- Every reference in the YAML is written `!ref <path>`. The tag is required: a reference place rejects a string without it, and a tagged value in any other place is rejected as not text.
- The loader reads a tagged scalar as `SpecificationReferenceText`, a frozen class holding the text that is not a `str`; `SpecificationReferenceDeclaration` takes only that class and parses its text as before, so a grammar error keeps its pydantic location. A tag on a mapping or a list is a read error.
- The places that take a reference or something else choose by the tag: `width` (reference or operand name) and layouts (reference or pattern).
- The two places that take a reference or a name, `width` and `excluded`, give their names the grammar `[A-Za-z0-9_]+`, so a reference written without its tag is not read as a name.
- The tags were added by a script: before every scalar value that is a whole reference by the grammar and has `/` or `#`, as text, leaving every other byte. The engine then read all 877 files.

Decided by the user.

## Options considered

Whether the tag is required:

| Criterion | A. Required | B. Optional |
|---|---|---|
| A string without the tag | An error | Told apart by its shape, as before |
| Reading a file alone tells references | Yes | No |
| Shape tests in the engine | Gone | Kept |
| Tests | 50 reference strings in 28 files become tagged values | Fewer change |

What the loader hands over for a tagged value:

| Criterion | A. A `SpecificationReferenceDeclaration`, built by the loader | B. A marker holding the text (not a `str`), which `SpecificationReferenceDeclaration` parses |
|---|---|---|
| Location of a grammar error | Raised while reading YAML: a line, no pydantic location | The pydantic location, as before |
| A string without the tag | Rejected | Rejected with "written `!ref`" |
| An untagged `{spec, path, members}` mapping | Passes as a reference unless code stops it | Rejected |
| New type | None; `main.py` and `reference.py` would import each other and code must move | One marker type |
| Tests | Model construction or a parse helper | The marker |

A marker that subclasses `str` was not considered further: a strict `str` place takes a subclass as plain text, so a tag in a text place would pass.

How the tags were added:

| Criterion | A. Tag every whole-reference scalar with `/` or `#` | B. Tag the YAML paths of the values the engine reads as references |
|---|---|---|
| The script knows the schema | No: one regular expression | Yes: it maps model fields back to keys (aliases, before-validators) |
| Wrong or missing tags | The changed engine reads all 877 files | The same |
| Result on the YAML of that day | The same | The same |

The name branches of `width` and `excluded`:

| Criterion | A. A name grammar type | B. An exception |
|---|---|---|
| A reference without its tag | An error | Read as a name until a later step checks names against `table` |
| New code | One name type and tests | None; the exception is recorded |
| Shape test | Not used to find references; it is the grammar of a name | None |

## Consequences

- Supersedes 0002. The YAML freeze was lifted for this change only and holds again after it.
- Amends 0049: `width` chooses its branch by the tag, not by the value's shape.
- `tests.specification` reads YAML through the engine's `read_yaml`, so the tag is registered in one place.
- The name grammar applies only to `width` and `excluded`; other name places are unchanged.
