# Architecture Decision Records

Each decision about the declaration YAML and the engine that reads it, with its reasons and the options considered. 0001 says how these records are kept.

| Number | Title | Status |
|---|---|---|
| 0001 | [Record decisions in ADRs](0001-record-decisions-in-adrs.md) | Accepted |
| 0002 | [The schema, not YAML tags, types the values](0002-schema-types-yaml-values.md) | Accepted |
| 0003 | [D1: An instruction form has one encoding](0003-d1-instruction-form-has-one-encoding.md) | Accepted |
| 0004 | [D2: `width: size` follows the form's size operand](0004-d2-size-width-follows-size-operand.md) | Accepted |
| 0005 | [D3: `variants[].bytes` sets the byte count of the payload item of the same key](0005-d3-variant-bytes-size-payload.md) | Accepted |
| 0006 | [D4: A payload item carries its byte count](0006-d4-payload-carries-its-byte-count.md) | Accepted |
| 0007 | [D5: Encoding fields are written as layout field lists](0007-d5-encoding-fields-are-layout-field-lists.md) | Accepted |
| 0008 | [D6: A form whose encoding is not decided is `tbd: true`](0008-d6-unencoded-forms-are-tbd.md) | Accepted |
| 0009 | [D7: The instruction's root `operands` define every operand](0009-d7-root-operands-define-every-operand.md) | Accepted |
| 0010 | [D8: `fixed` and `payload` are lists of items with `operand`](0010-d8-fixed-and-payload-are-operand-lists.md) | Accepted |
| 0011 | [D9: `computed` in `repcc_observes` is a reserved word](0011-d9-computed-is-a-reserved-word.md) | Accepted |
