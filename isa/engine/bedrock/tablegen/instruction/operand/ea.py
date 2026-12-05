"""An EA operand: an effective address of the forms of its profile that the operand does not exclude."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.instruction.operand import ScaleGroup
from bedrock.instruction.operand.ea import EaOperand
from bedrock.tablegen.declaration.entity import identifier
from bedrock.tablegen.instruction.operand import Context, OperandKind

# The bits of the target's mask of the EA forms that an operand kind takes.
_FORM_MASK_BITS = 64


@dataclass(frozen=True)
class EaOperandRecord:
    """The EA operand kind (`<name>Kind`) and the EA operand of that kind."""

    name: str
    ordinal: int
    profile: str
    mask: int
    width: int
    scale: str


class EaOperandKind(OperandKind[EaOperand]):
    operand_type = EaOperand

    def record(self, operand: EaOperand, context: Context) -> str:
        profile = operand.profile.target
        forms = profile.all_forms
        if len(forms) > _FORM_MASK_BITS:
            raise LoadError(f"{profile.path}: more than {_FORM_MASK_BITS} EA forms do not fit an operand kind's mask")
        excluded = {reference.path for reference in operand.exclude}
        width = context.width(operand) or 0
        scale = ""
        found = context.scale(operand)
        if isinstance(found, ScaleGroup):
            if any(form.YIELDS_VALUE and form.path not in excluded for form in forms):
                raise LoadError(f"{context.where}: EA operand {operand.name} has an immediate form and no fixed width")
            scale = found.group.target.identity
        name = f"EA{identifier(profile.identity)}W{width or scale}" + "".join(
            "No" + name for name in sorted(identifier(form.identity) for form in forms if form.path in excluded)
        )
        return context.records.add(
            EaOperandRecord(
                name=name,
                ordinal=context.records.ordinal(name),
                profile=identifier(profile.identity),
                mask=sum(1 << index for index, form in enumerate(forms) if form.path not in excluded),
                width=width,
                scale=scale,
            )
        )
