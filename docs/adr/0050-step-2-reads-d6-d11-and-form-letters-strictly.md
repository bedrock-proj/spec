# 0050. Step 2 reads D6, D11 and the form letters strictly

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document), "제안(내가 정함)"; conversation of 2026-12-06 (session 10ca558c); commit 83817f627

## Context

Step 2 checks instruction forms and aliases at load (0035, 0042). Three of its checks rest on readings that the records leave open:

- D11 says the loader checks that an alias `operand` is a `kind: table` field (0013), without saying in which forms. The only alias today is REPcc's, and REPcc has one form.
- The inventory's application notes check that an instruction form's field letters do not repeat; no decision says so.
- D6 says that for a `tbd: true` form the loader does not check the field letters against the pattern (0008). It speaks only of letters.

## Decision

- An alias `operand` must be a `kind: table` field in every form. The alias fixes that operand, so it cannot apply to a form without it.
- An instruction form's field letters differ, in the form's after-validator, as the inventory's application check writes it.
- A `tbd` form skips only the comparison of its encoding letters with its field letters; its operand checks and duplicate checks apply, since D6 speaks only of letters.

Proposed by the builder; confirmed by the user.

## Options considered

Not recorded.

## Consequences

- The user confirmed all three readings on 2026-12-06.
