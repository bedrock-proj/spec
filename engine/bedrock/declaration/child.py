"""A field whose value is read from a file of its own: a child of the declaration."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar, get_args

from pydantic import GetCoreSchemaHandler, ValidationError, ValidationInfo
from pydantic_core import CoreSchema, PydanticCustomError, core_schema

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import read_declaration
from bedrock.declaration.reading import CHILD_FAILED, DeclarationReading

# The default of a child field. A child is never written in its parent's file, so its field never has a value of its
# own; validating this default reads the child. YAML never gives `...`, and a report shows it as `Ellipsis`.
NOT_WRITTEN = ...


def _declaration(source: object) -> type[DirectoryDeclaration]:
    if isinstance(source, type) and issubclass(source, DirectoryDeclaration):
        return source
    raise TypeError("a child is a DirectoryDeclaration")


def child_type(source: object) -> Callable[[], type[DirectoryDeclaration]]:
    """The child type that `source` names, checked now. A type parameter of an open frame is checked when a read asks
    for it: only the frame's closings, where it is a class, are read."""
    if isinstance(source, TypeVar):
        return lambda: _declaration(source)
    declaration = _declaration(source)
    return lambda: declaration


def read_child(
    declaration: type[DirectoryDeclaration], info: ValidationInfo, directory: str, optional: bool
) -> DirectoryDeclaration | None:
    """The child `declaration` at `directory`, relative to the directory being read.

    An optional child whose file is absent is `None`. A child that fails has its errors in the reading; its field
    fails with an error that its parent's report drops.
    """
    reading = DeclarationReading.of(info)
    if reading is None:
        raise PydanticCustomError("declaration_child_without_directory", "no directory to read children from")
    reading = reading.below(directory)
    if optional and declaration.FILE is not None and not (reading.directory / declaration.FILE).exists():
        return None
    try:
        return read_declaration(declaration, reading)
    except ValidationError:
        raise PydanticCustomError(CHILD_FAILED, "the child does not validate") from None


@dataclass(frozen=True)
class Child:
    """The mark of a child field: `Annotated[ChildT, Child("leaves")]`, or `Annotated[ChildT | None, Child(".",
    optional=True)]`. The child is read at `directory`, relative to its parent's, from `ChildT.FILE`. An optional
    child whose file is absent is `None`. The field takes no key in its parent's file."""

    directory: str = "."
    optional: bool = False

    def __get_pydantic_core_schema__(self, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        members = get_args(source)
        if self.optional:
            if len(members) != 2 or type(None) not in members:
                raise TypeError("an optional child is written `ChildT | None`")
            (member,) = (member for member in members if member is not type(None))
        elif type(None) in members:
            raise TypeError("a child written `ChildT | None` is marked `optional=True`")
        else:
            member = source
        child = child_type(member)

        def read(value: object, info: ValidationInfo) -> object:
            if value is not NOT_WRITTEN:
                raise PydanticCustomError("declaration_child_written", "a child is read from its own file")
            return read_child(child(), info, self.directory, self.optional)

        return core_schema.with_default_schema(
            core_schema.with_info_before_validator_function(read, handler(source)),
            default=NOT_WRITTEN,
            validate_default=True,
        )
