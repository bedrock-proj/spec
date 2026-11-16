"""Engine code of the VECTOR extension."""

from bedrock.register.width import WidthRule

WIDTH_RULES: tuple[WidthRule, ...] = (
    WidthRule("VLEN", lambda vlen: vlen),
    WidthRule("VLEN/8", lambda vlen: vlen // 8),
)
