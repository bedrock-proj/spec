"""What the generation figure of an EA form shows: the terms that make its address or its operand. The template
ea_flow.tex.j2 lays the terms out.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.ea.address import Address, FieldRegister, FixedRegister, Update
from bedrock.ea.form import EaForm
from bedrock.ea.form.compact.memory import MemoryForm, PayloadRole
from bedrock.ea.form.extended import ExtendedForm
from bedrock.ea.update import UpdateAmount


@dataclass(frozen=True)
class Box:
    """A value in the figure: the label of its row and the text in its box."""

    label: str
    text: str


@dataclass(frozen=True)
class Register(Box):
    """A register term. An autoupdate changes it by amount, after use (post) or before use."""

    update: Update | None = None
    amount: str | None = None

    @property
    def post(self) -> bool:
        return self.update is Update.POST_INC

    @property
    def sign(self) -> str:
        return "+" if self.update is Update.POST_INC else "$-$"


@dataclass(frozen=True)
class Flow:
    """start, then plus the displacement, then plus the index times the scale, gives the result. memory marks a
    result that points to the operand in memory.
    """

    start: Box
    displacement: Box | None
    index: Register | None
    scale: Box | None
    result: Box
    memory: bool

    @property
    def rows(self) -> int:
        """The rows of the figure, one for each term, update and result."""
        terms = [self.start, self.displacement, self.index, self.scale, self.result]
        updates = [term for term in (self.start, self.index) if isinstance(term, Register) and term.update]
        return sum(term is not None for term in terms) + len(updates) + self.memory


def flow(form: EaForm, amounts: tuple[UpdateAmount, UpdateAmount]) -> Flow:
    """The figure of a form with the profile's base and index amounts."""
    if isinstance(form, MemoryForm):
        if form.role is PayloadRole.ABSOLUTE:
            return _memory(Box("ABSOLUTE ADDRESS", "absolute"), None, None)
        displacement = any(variant.payload is not None for variant in form.variants)
        return _address(form, form.address, displacement, amounts)
    if isinstance(form, ExtendedForm):
        return _address(form, form.address, True, amounts)
    return Flow(Box("IMMEDIATE DATA", "immediate"), None, None, None, Box("OPERAND", "IMMEDIATE VALUE"), False)


def _address(form: EaForm, address: Address, displacement: bool, amounts: tuple[UpdateAmount, ...]) -> Flow:
    base_amount, index_amount = amounts
    start = (
        _register(form, "BASE REGISTER", address.base, base_amount)
        if address.base is not None
        else Box("ZERO BASE", "0")
    )
    index = _register(form, "INDEX REGISTER", address.index, index_amount) if address.index is not None else None
    return _memory(start, Box("DISPLACEMENT", "displacement") if displacement else None, index)


def _register(form: EaForm, label: str, register: FieldRegister | FixedRegister, amount: UpdateAmount) -> Register:
    if isinstance(register, FieldRegister):
        group = dict(form.fields.labelled())[register.field].group.get()
        text = f"{group.notation}({register.field})"
    else:
        text = register.target.get().name
    return Register(label, text, register.update, amount.notation if register.update is not None else None)


def _memory(start: Box, displacement: Box | None, index: Register | None) -> Flow:
    scale = Box("SCALE", "scale") if index is not None else None
    return Flow(start, displacement, index, scale, Box("OPERAND POINTER", "EFFECTIVE ADDRESS"), True)
