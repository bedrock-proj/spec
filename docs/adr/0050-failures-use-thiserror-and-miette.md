# 0050. Failures use thiserror and miette

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

A failure is at its place (0041): the file and the span of the value that fails. Step 2 reads every file and reports every failed file at once (0042). Step 3 has three stages, each of which collects every failure and stops before the next (0043).

## Decision

- Each step's failure kinds are a thiserror enum: steps 1 and 2 (reading), and step 3's assembling, references and checks. Every failure has a file, a span, a kind and a message.
- miette shows the YAML piece with the failing span underlined, and reports one stage's failures together with `#[related]`.
- Step 2 reads all nine starting points and ends after collecting the failures of every file (0042). Within one record, too, it collects every place that fails.
- Tests check a failure's kind (its enum variant) and its place, not the message a person reads.

Decided by the user: thiserror and miette; a stage's failures reported together with `#[related]`; step 2 collecting the failures of every file before it ends (0042). The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: step 2 collects every failing place within one record; tests check the kind and the place.

## Options considered

| Criterion | thiserror and miette | annotate-snippets | One line for each failure |
|---|---|---|---|
| The YAML piece | Shown, underlined | Not recorded | Not shown |
| Code for collecting and rendering | miette's | Written by hand | Not recorded |

## Consequences

- The step 3 failure kinds are in the assembly crate (0044).
