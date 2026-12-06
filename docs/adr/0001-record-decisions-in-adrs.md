# 0001. Record decisions in ADRs

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session 27bc2151), after the engine rebuild commit 439120d92

## Context

The YAML schema decisions (D1–D26) and the engine structure decisions were made in conversation and written into working documents that are not committed. The repository kept their results (the YAML, the engine code) and a few code comments, but not the reasons or the options that were turned down.

The next steps (same-file name checks, the node tree and loader) bring decisions whose reasons the code cannot show. The first of them checks names by changing pydantic's validation context during validation, a use the pydantic documentation does not show; read without its reason, it looks like a hack to remove.

## Decision

Record each decision as an Architecture Decision Record in `docs/adr/NNNN-<kebab-title>.md`, in English, committed. `docs/adr/README.md` lists them. The decisions made so far are written backwards from their records (0002–0042).

Each record has a Status (`Accepted` or `Superseded by NNNN`), a Date, a Source, and the sections Context, Decision, Options considered and Consequences. Options considered lists only options found in the records, each with its costs on the same criteria; where none was recorded it says so. Decision ends by saying who decided.

The working documents stay working documents and are not committed.

Decided by the user. The location, the language and the format are the builder's call, which the user accepted.

## Options considered

| Criterion | ADRs in the repository | One project design document in the repository | As now: working documents and code comments |
|---|---|---|---|
| Reasons kept in the repository | For each decision, with its alternatives and costs | Yes, but each rewrite buries the earlier reasoning in git history | No |
| When a decision changes | A new ADR; the old one is marked superseded | The document is rewritten | The working document is rewritten |
| Added work | About a page per decision, one directory | Keeping one document in step with the code | None |

## Consequences

- A decision is not finished until its ADR is written.
- Decisions that were never written with their alternatives say `Not recorded.` under Options considered rather than reconstructing them.
- A changed decision gets a new ADR; the old one stays, with its status changed.
