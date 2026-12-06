"""A field of a layout: the bits its letter marks in the pattern, and what they hold."""

from typing import Generic, Never, TypeVar

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.named_value import NamedValueDeclaration
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.set import ScalarSetDeclaration

KindT = TypeVar("KindT", covariant=True)


# Every layout but the page table's linear address (D22) has the same field keys; only the `kind` words differ, so each
# layout that has them closes this frame with its words (index{number, predicate}, frame{event_code, ...}, ...).
class GenericBitLayoutFieldDeclaration(Declaration, Generic[KindT]):  # noqa: UP046
    """A field whose `kind` words a layout chooses.

    `values` names its values, `allowed` restricts them, `value` fixes one, and `tbd` leaves it undecided. `state` is
    the state the field holds. In a state record, `slots` names the slots (one, or a range) whose presence the field
    gives, and `initial` is its value after reset.
    """

    name: str
    letter: BitLayoutFieldLetter
    description: LatexString
    kind: KindT | None = None
    values: ListCollection[NamedValueDeclaration] = ()
    allowed: ScalarSetDeclaration[int] | None = None
    value: int | None = None
    tbd: bool = False
    state: SpecificationReferenceDeclaration | None = None
    slots: str | InclusiveRangeDeclaration[str] | None = None
    initial: int | None = None


class BitLayoutFieldDeclaration(GenericBitLayoutFieldDeclaration[Never]):
    """A field of a layout whose fields have no `kind`."""
