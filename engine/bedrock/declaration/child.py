"""A field whose value is read from a file of its own: a child of the declaration."""

from dataclasses import dataclass
from typing import get_args

from pydantic import GetCoreSchemaHandler, ValidationError, ValidationInfo
from pydantic_core import CoreSchema, PydanticCustomError, core_schema

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import read_declaration
from bedrock.declaration.reading import CHILD_FAILED, DeclarationReading

# The default of a child field. A child is never written in its parent's file, so its field never has a value of its
# own; validating this default reads the child.
NOT_WRITTEN = object()


def read_child(source: object, info: ValidationInfo, directory: str, optional: bool) -> DirectoryDeclaration | None:
    """The child of type `source` at `directory`, relative to the directory being read.

    An optional child whose file is absent is `None`. A child that fails has its errors in the reading; its field
    fails with an error that its parent's report drops.
    """
    if not (isinstance(source, type) and issubclass(source, DirectoryDeclaration)):
        raise TypeError("a child is a DirectoryDeclaration")
    reading = DeclarationReading.of(info)
    if reading is None:
        raise PydanticCustomError("declaration_child_without_directory", "no directory to read children from")
    reading = reading.below(directory)
    if source.FILE is not None and not (reading.directory / source.FILE).exists():
        if optional:
            return None
        path = str(reading.directory / source.FILE)
        raise PydanticCustomError("declaration_child_missing", "no file {path}", {"path": path})
    try:
        return read_declaration(source, reading)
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
        child = next(member for member in get_args(source) if member is not type(None)) if self.optional else source

        def read(value: object, info: ValidationInfo) -> object:
            if value is not NOT_WRITTEN:
                raise PydanticCustomError("declaration_child_written", "a child is read from its own file")
            return read_child(child, info, self.directory, self.optional)

        return core_schema.with_default_schema(
            core_schema.with_info_before_validator_function(read, handler(source)),
            default=NOT_WRITTEN,
            validate_default=True,
        )
