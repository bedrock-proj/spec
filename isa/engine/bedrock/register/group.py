"""Architectural `RegisterGroup` owning member registers and width rules (D5, D7)."""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import ConfigDict, ValidationInfo, field_validator
from pydantic import Field as PydanticField

from bedrock.declaration.collection import Collection, empty_collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.specification import Spec
from bedrock.register import Register, find_by_role
from bedrock.register.width import WidthRule


class RegisterGroup(Entity):
    """Group of registers sharing width and encoding rules (`registers/<group>/group.yaml`)."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    width: int | WidthRule
    encoded: bool
    notation: str | None = None
    pair_notation: str | None = None
    members: Collection[Name, Register] = PydanticField(default_factory=lambda: empty_collection("members", Register))

    @classmethod
    def with_width_rules(cls, rules: Mapping[str, WidthRule]) -> type[RegisterGroup]:
        """Return a validator subclass resolving string widths against `rules`."""

        class _BoundRegisterGroup(RegisterGroup):
            @field_validator("width", mode="before")
            @classmethod
            def _resolve_rule(cls, raw: object, info: ValidationInfo) -> int | WidthRule:
                if isinstance(raw, str) and raw in rules:
                    return rules[raw]
                return cls._parse_width(raw, info)

        return _BoundRegisterGroup

    @field_validator("width", mode="before")
    @classmethod
    def _parse_width(cls, raw: object, info: ValidationInfo) -> int | WidthRule:
        if isinstance(raw, WidthRule):
            return raw
        if isinstance(raw, bool):
            raise ValueError(f"register group width cannot be bool ({raw!r})")
        if isinstance(raw, int):
            if raw <= 0:
                raise ValueError(f"register group width must be positive, got {raw}")
            return raw
        if isinstance(raw, str):
            context = info.context
            if isinstance(context, Mapping):
                rules = context.get("width_rules")
                if isinstance(rules, Mapping) and raw in rules:
                    rule = rules[raw]
                    if isinstance(rule, WidthRule):
                        return rule
            raise ValueError(f"unknown register width rule {raw!r}")
        raise ValueError(f"invalid register group width {raw!r}")

    @property
    def is_architectural_name(self) -> bool:
        return self.identifier is None

    @property
    def bits(self) -> int | None:
        return self.width if isinstance(self.width, int) else None

    @property
    def rule(self) -> WidthRule | None:
        return self.width if isinstance(self.width, WidthRule) else None

    @property
    def width_text(self) -> str:
        return str(self.width) if isinstance(self.width, int) else self.width.name

    def check_members(self, spec: Spec) -> None:
        """Validate group encoding constraints, member widths, value tables, and unique roles."""
        if self.rule is not None:
            self.rule.values(spec)
        if self.encoded and not any(reg.encoding is not None for reg in self.members):
            raise LoadError(f"{self.path} is encoded, so at least one member must declare an encoding")
        seen_encodings: dict[int, Register] = {}
        for reg in self.members:
            if reg.role is not None:
                find_by_role(spec, reg.role)
            if reg.encoding is not None:
                if not self.encoded:
                    raise LoadError(f"{reg.path}: {self.path} is not encoded, so members cannot declare encoding")
                if reg.encoding in seen_encodings:
                    other = seen_encodings[reg.encoding]
                    raise LoadError(f"{reg.path}: duplicate encoding {reg.encoding} already used by {other.path}")
                seen_encodings[reg.encoding] = reg
            layout = reg.effective_layout
            if layout is not None:
                if self.rule is not None:
                    raise LoadError(
                        f"{reg.path}: {self.path} has width rule {self.width_text}, so members cannot declare a layout"
                    )
                if layout.width != self.bits:
                    raise LoadError(
                        f"{reg.path}: layout is {layout.width} bits; {self.path} registers are {self.width_text} bits"
                    )
                layout.check_value_tables()

    def check_selector_width(self, width: int, *, per_value: int = 1, where: str = "") -> None:
        """Verify every encoded member fits in a `width`-bit field (`encoding // per_value < 2**width`)."""
        prefix = f"{where}: " if where else ""
        limit = 1 << width
        for reg in self.members:
            if reg.encoding is not None and reg.encoding // per_value >= limit:
                raise LoadError(f"{prefix}{width}-bit selector cannot encode {reg.path} (encoding {reg.encoding})")

    def member_by_encoding(self, encoding: int) -> Register | None:
        """Return the member register with `encoding`, if any."""
        return next((reg for reg in self.members if reg.encoding == encoding), None)

    def pair_name(self, pair_index: int) -> str:
        """Return architectural register-pair spelling for `pair_index` (U-040)."""
        if self.pair_notation is None:
            raise LoadError(f"{self.path}: register group has no pair_notation")
        return self.pair_notation.replace("n", str(pair_index))

    def __str__(self) -> str:
        return self.identifier or self.name
