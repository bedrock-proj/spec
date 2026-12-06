# 0019. D17: plt forms are a list with a property-bit selector

Status: Accepted
Date: 2026-12-06
Source: Inventory D17 and its application notes; conversation of 2026-12-06 (session 828cb3c3, messages 749–815)

## Context

`elf/plt.yaml` had `forms: {default: [...], CFI: [...]}`. The text (`elf/chapters/dynamic_linking.tex`) chooses the CFI form when the image's `GNU_PROPERTY_BEDROCK_FEATURE_1_AND` has `GNU_PROPERTY_BEDROCK_FEATURE_1_CFI`, and the default form otherwise: the key is chosen by this property bit, not by the CFI extension. The YAML did not record that link.

## Decision

plt `forms` is a list collection `{name, selector, instructions}`. The CFI form's `selector` is `elf/properties#GNU_PROPERTY_BEDROCK_FEATURE_1_AND.GNU_PROPERTY_BEDROCK_FEATURE_1_CFI`; the default form has no `selector`. A reference `selector` is the same as page_table `formats`' `selector`. The loader checks that exactly one form has no `selector`.

Decided by the user (option 3).

## Options considered

| Criterion | 1. Word keys | 2. Keys are extension names | 3. The YAML records the selector |
|---|---|---|---|
| YAML | None | None | `forms` becomes a list with `selector` on CFI |
| Schema | Keys are words {default, CFI} | `CFI` names an extension; `default` is reserved | `selector` is a reference, like page_table's |
| Loaded shape | Two named instruction lists | One list joined to the CFI extension, one default | Which property bit chooses which form |
| Agrees with the text | The rule is only in the text | Joins the rule to the extension, which is wrong | Yes |
| Freeze | Kept | Kept | Reopens `elf/plt.yaml` |

## Consequences

- Applied to the YAML on 2026-12-06.
- The engine checks that exactly one form has no `selector`.
