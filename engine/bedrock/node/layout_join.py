"""The layout of a base item with the fields an extension's fragment adds to it."""

from pydantic import ValidationError

from bedrock.declaration.layout.main import BitLayoutField, GenericBitLayoutPatternDeclaration


def join_bit_layouts[FieldT: BitLayoutField](
    base: GenericBitLayoutPatternDeclaration[FieldT], fragment: GenericBitLayoutPatternDeclaration[FieldT]
) -> GenericBitLayoutPatternDeclaration[FieldT]:
    """`base` with the fields of `fragment`, made with `base`'s type so that its checks run again.

    The fragment writes its field letters where the base pattern has `_`, and `_` everywhere else. Raise `ValueError`
    when it does not, or when the joined layout fails its checks (a letter or name written twice).
    """
    if len(fragment.pattern) != len(base.pattern):
        raise ValueError(f"the fragment pattern has {len(fragment.pattern)} bits, the base {len(base.pattern)}")
    bits: list[str] = []
    for index, (own, added) in enumerate(zip(base.pattern, fragment.pattern, strict=True)):
        bit = len(base.pattern) - 1 - index
        if added == "_":
            bits.append(own)
        elif added in "01":
            raise ValueError(f"the fragment writes {added!r} at bit {bit}; a fragment writes field letters and `_`")
        elif own != "_":
            raise ValueError(f"the fragment field {added!r} takes bit {bit}, which the base pattern writes {own!r}")
        else:
            bits.append(added)
    try:
        return type(base)(pattern="".join(bits), fields=[*base.fields, *fragment.fields])
    except ValidationError as error:
        raise ValueError(f"the joined layout fails: {error}") from None
