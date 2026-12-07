# 0039. Declarations are strict

Status: Accepted
Date: 2026-12-06
Source: Engine structure design (goals, constraints, failure criteria); conversation of 2026-12-06 (session a37913f7, messages 138 and 284–302; session 7c7c439f, message 3000)

## Context

The engine reads one YAML declaration file as the types the schema inventory gives (0051).

## Decision

Every part of a declaration file rejects keys it does not name and takes no coercion.

The builder's call.

## Options considered

Not recorded.

## Consequences

- Which keys and words a module's types take is 0037.
