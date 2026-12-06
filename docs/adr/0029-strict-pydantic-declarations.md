# 0029. Declarations are strict, frozen pydantic models

Status: Accepted
Date: 2026-12-06
Source: Engine structure design (goals, constraints, failure criteria); conversation of 2026-12-06 (session a37913f7, messages 138 and 284–302; session 7c7c439f, message 3000); `bedrock.declaration.main`

## Context

The engine reads one YAML declaration file as the types the schema inventory gives (0032). The tools already in the project were pydantic 2.12 (a dependency: `extra="forbid"` rejects unknown keys, `Literal` fits fixed words, a callable `Discriminator` tells branches apart by shape, `RootModel` fits list collections), ruamel.yaml 0.18 (YAML 1.2, line and column on each node), lark 1.3.1 and hatchling. The user set that types must stand up for static checking: when the types are not right the code falls apart, agents' code above all. The design counts it as failure when mypy strict (with the pydantic plugin) or pyright strict cannot see a model's fields; assembling classes at run time (registered unions, `create_model`) is such a failure.

## Decision

Every part of a declaration file is a subclass of `Declaration`, a pydantic `BaseModel` with `extra="forbid"`, `frozen=True` and `strict=True`: it rejects keys it does not name, takes no coercion, and cannot be changed after reading. Every model class is written out in a source file so that mypy and pyright see it. A declaration is read by the function `load(declaration, directory)`. It reads the declaration's file in `directory`, if it has one, with ruamel.yaml (safe, pure), validates the file's data as the given class (an empty mapping when it has no file), and reads its children (0055). `load` is a function rather than a method so that it takes none of a model's names, and a YAML key such as C ABI `memory_order`'s `load` can be a field. A model's names are pydantic's `model_*`, and a `DirectoryDeclaration` adds `FILE`, `references` and `hold` (0055, 0056).

The static-type requirement is the user's. Pydantic, already a dependency, was used without a recorded choice; that, strict, frozen and `load` as a function are the builder's call.

## Options considered

Not recorded.

## Consequences

- A model rejects keys it does not name: `extra="forbid"`.
- A YAML key named like an attribute of the model's metaclass needs an alias (0040).
- How extensions widen these classes without assembling them at run time is 0033.
