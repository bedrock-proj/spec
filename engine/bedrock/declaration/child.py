"""A field whose value is read from a file of its own: a child of the declaration."""

from collections.abc import Callable, Hashable
from dataclasses import dataclass
from types import UnionType
from typing import Annotated, TypeVar, Union, get_args, get_origin

from pydantic import GetCoreSchemaHandler, Tag, ValidationError, ValidationInfo
from pydantic_core import CoreSchema, PydanticCustomError, core_schema

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import read_chosen_declaration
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


def _branches(members: tuple[object, ...]) -> dict[Hashable, type[DirectoryDeclaration]]:
    # Each branch of a child union by its tag. The branches share one file.
    branches: dict[Hashable, type[DirectoryDeclaration]] = {}
    for member in members:
        tags = [mark.tag for mark in get_args(member)[1:] if isinstance(mark, Tag)]
        if get_origin(member) is not Annotated or len(tags) != 1:
            raise TypeError("a branch of a child union is written `Annotated[ChildT, Tag(...)]`")
        branches[tags[0]] = _declaration(get_args(member)[0])
    if len({branch.FILE for branch in branches.values()}) != 1:
        raise TypeError("the branches of a child union have the same FILE")
    # The field's union takes the child read by its class, which agrees with the branch chosen by the data only when no
    # branch is an instance of another's class.
    if any(one is not other and issubclass(one, other) for one in branches.values() for other in branches.values()):
        raise TypeError("no branch of a child union is a subclass of another")
    return branches


def read_child(
    declaration: type[DirectoryDeclaration], info: ValidationInfo, directory: str, optional: bool
) -> DirectoryDeclaration | None:
    """The child `declaration` at `directory`, relative to the directory being read.

    An optional child whose file is absent is `None`. A child that fails has its errors in the reading; its field
    fails with an error that its parent's report drops.
    """
    return _read_chosen_child(declaration.FILE, lambda _: declaration, info, directory, optional)


def _read_chosen_child(
    file: str | None,
    choose: Callable[[object], type[DirectoryDeclaration] | None],
    info: ValidationInfo,
    directory: str,
    optional: bool,
) -> DirectoryDeclaration | None:
    # The child that `choose` gives for the data of `file` at `directory`, read as `read_child` reads it.
    reading = DeclarationReading.of(info)
    if reading is None:
        raise ValueError("no directory to read children from")
    reading = reading.below(directory)
    if optional and file is not None and not (reading.directory / file).exists():
        return None
    try:
        return read_chosen_declaration(file, choose, reading)
    except ValidationError:
        raise PydanticCustomError(CHILD_FAILED, "the child does not validate") from None


@dataclass(frozen=True)
class Child:
    """The mark of a child field: `Annotated[ChildT, Child("leaves")]`, or `Annotated[ChildT | None, Child(".",
    optional=True)]`. The child is read at `directory`, relative to its parent's, from `ChildT.FILE`. An optional
    child whose file is absent is `None`. The field takes no key in its parent's file.

    A child of one of several types is a union of tagged branches that share one `FILE`, discriminated by a function
    written before the mark: `Annotated[Annotated[A, Tag("a")] | Annotated[B, Tag("b")], Discriminator(
    KeyDiscriminator(...)), Child(".")]`. The file is read once; the discriminator chooses the branch from its data,
    and again from the class of the child read."""

    directory: str = "."
    optional: bool = False

    def __get_pydantic_core_schema__(self, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        members = get_args(source)
        schema = handler(source)
        if self.optional:
            if len(members) != 2 or type(None) not in members:
                raise TypeError("an optional child is written `ChildT | None`")
            (member,) = (member for member in members if member is not type(None))
        elif type(None) in members:
            raise TypeError("a child written `ChildT | None` is marked `optional=True`")
        elif get_origin(source) in (Union, UnionType):
            return self._union_schema(members, schema)
        else:
            member = source
        child = child_type(member)

        def read(value: object, info: ValidationInfo) -> object:
            if value is not NOT_WRITTEN:
                raise ValueError("a child is read from its own file")
            return read_child(child(), info, self.directory, self.optional)

        return self._schema(read, schema)

    def _union_schema(self, members: tuple[object, ...], schema: CoreSchema) -> CoreSchema:
        branches = _branches(members)
        (file,) = {branch.FILE for branch in branches.values()}
        if schema["type"] != "tagged-union" or not callable(discriminator := schema["discriminator"]):
            raise TypeError("a child union is discriminated by a function written before the mark")

        def choose(data: object) -> type[DirectoryDeclaration] | None:
            return branches.get(discriminator(data))

        def read(value: object, info: ValidationInfo) -> object:
            if value is not NOT_WRITTEN:
                raise ValueError("a child is read from its own file")
            return _read_chosen_child(file, choose, info, self.directory, False)

        return self._schema(read, schema)

    @staticmethod
    def _schema(read: core_schema.WithInfoValidatorFunction, schema: CoreSchema) -> CoreSchema:
        # `read` reads the child when its field is validated with the default.
        return core_schema.with_default_schema(
            core_schema.with_info_before_validator_function(read, schema),
            default=NOT_WRITTEN,
            validate_default=True,
        )
