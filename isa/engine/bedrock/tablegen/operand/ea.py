"""EA operands: the compact selector in a field and what it selects, one operand kind per profile, forms and width."""

from __future__ import annotations

from bedrock.errors import LoadError
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.group.register import RegisterOperand
from bedrock.local_name import LocalName
from bedrock.register.group import RegisterGroup
from bedrock.tablegen.operand import Context, OperandRenderer
from bedrock.tablegen.table import profile_name
from bedrock.tablegen.td import identifier, string

# The EA form kinds whose payload is the operand's value at its width.
IMMEDIATE_KINDS = frozenset({"immediate", "float_immediate"})


def _implementation_group(operand: EaOperand) -> RegisterGroup | None:
    """The register group whose width the operand takes, when that width follows an implementation width rule."""
    if not isinstance(operand.width, LocalName):
        return None
    target = operand.width.get()
    if not isinstance(target, RegisterOperand):
        return None
    group = target.group.get()
    return group if isinstance(group.width, str) else None


class EaRenderer(OperandRenderer[EaOperand]):
    operand_type = EaOperand

    def operand(self, operand: EaOperand, context: Context) -> str:
        profile = operand.profile.get()
        forms = profile.all_forms
        if len(forms) > 64:
            raise LoadError(f"{profile.path}: more than 64 EA forms do not fit an operand kind's form mask")
        excluded = {reference.get().path for reference in operand.exclude}
        mask = sum(1 << index for index, form in enumerate(forms) if form.path not in excluded)
        width = context.width(operand)
        scale = ""
        if width is None:
            # The width of a register group that follows an implementation width rule: a line writes the group's
            # identifier as the scale (U-285). An immediate form would need the width of its payload.
            group = _implementation_group(operand)
            immediates = [form for form in forms if form.kind in IMMEDIATE_KINDS and form.path not in excluded]
            if group is None or immediates:
                raise LoadError(f"{context.where}: EA operand {operand.name} has no width")
            width, scale = 0, group.identifier
        names = sorted(identifier(form.identity) for form in forms if form.path in excluded)
        kind = f"EA{profile_name(profile)}W{width or scale}" + "".join("No" + name for name in names)
        # The enum value of a kind is the order in which the records first use it.
        index = context.definitions.number(kind + "Kind")
        context.definitions.define(
            kind + "Kind",
            f"BedrockEAOperandKind<{index}, {string(profile_name(profile))}, {mask}, {width}, {string(scale)}>",
        )
        return context.definitions.define(kind, f"BedrockEAOperand<{string(kind + 'Kind')}>")
