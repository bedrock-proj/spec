"""The base of every model that reads a part of a declaration file, and the reading of declaration files."""

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, cast, get_args

from pydantic import BaseModel, ConfigDict, ValidationError
from pydantic_core import ErrorDetails, InitErrorDetails, PydanticCustomError
from pydantic_core.core_schema import ErrorType
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.reading import CHILD_FAILED, DeclarationReading
from bedrock.declaration.reference_text import SpecificationReferenceText

# `DirectoryDeclaration` is a `Declaration`, defined below; its module imports this one. The functions name it only in
# their type parameters' bounds, which Python evaluates only when asked.
if TYPE_CHECKING:
    from bedrock.declaration.directory import DirectoryDeclaration

# The error types pydantic knows, which it rebuilds from a type and a context.
_PYDANTIC_ERROR_TYPES = frozenset(get_args(ErrorType))


def read_yaml(path: Path) -> object:
    """The YAML file at `path` as plain data, with `!ref` values as `SpecificationReferenceText`."""
    yaml = YAML(typ="safe", pure=True)
    yaml.register_class(SpecificationReferenceText)  # pyright: ignore[reportUnknownMemberType]
    # ruamel.yaml leaves `load` unannotated; this is the one place the engine calls it.
    return cast(object, yaml.load(path))  # pyright: ignore[reportUnknownMemberType]


class Declaration(BaseModel):
    """A part of a declaration file. It is frozen, takes no coercion, and rejects a key it does not name."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


# A function rather than a method: a model then has no name of its own besides pydantic's `model_*`, so a YAML key
# (C ABI `memory_order` has `load`) can be a field. The exception is a name of the model's metaclass: pydantic looks a
# field's default up on the class, finds the metaclass attribute, and takes it as the default. A field for the key
# `register` (ABCMeta.register) is therefore `register_` with the alias `register`.
def load[DeclarationT: DirectoryDeclaration](declaration: type[DeclarationT], directory: Path) -> DeclarationT:
    """Read `declaration` at `directory`: its file there and every child below. When any file fails, raise a
    `DeclarationLoadError` with the errors of every file that failed."""
    return _read_below(directory, lambda reading: read_declaration(declaration, reading))


def validate[DeclarationT: Declaration](
    declaration: type[DeclarationT], data: object, directory: Path | None = None
) -> DeclarationT:
    """Validate `data` as `declaration`, with a context of its own that the checks of one file share.

    Its children are read from `directory`. When one fails, raise a `DeclarationLoadError` with the errors of every
    file that failed, and those of `data` noted with `directory`.
    """
    if directory is None:
        return declaration.model_validate(data, context={})
    place = directory

    def validated(reading: DeclarationReading) -> DeclarationT:
        try:
            return declaration.model_validate(data, context=reading.context())
        except ValidationError as error:
            # Without a failed child, the error is the data's alone, and is raised as it is.
            if reading.errors:
                _collect(error, place, reading)
            raise

    return _read_below(directory, validated)


def read_declaration[DeclarationT: DirectoryDeclaration](
    declaration: type[DeclarationT], reading: DeclarationReading
) -> DeclarationT:
    """Read `declaration` at the reading's directory: its file there, or `{}` when it has none, and every child below.

    When it fails, its own errors, noted with its path, join the reading's errors, and its `ValidationError` is raised.
    """
    path = reading.directory if declaration.FILE is None else reading.directory / declaration.FILE
    try:
        data: object = {} if declaration.FILE is None else _read_file(path)
        return declaration.model_validate(data, context=reading.context())
    except ValidationError as error:
        _collect(error, path, reading)
        raise


def _read_below[ResultT](directory: Path, read: Callable[[DeclarationReading], ResultT]) -> ResultT:
    # `read` validates at `directory` with a new reading. Once any file has failed, the files' errors are raised as one.
    reading = DeclarationReading(directory, [])
    try:
        return read(reading)
    except ValidationError:
        if not reading.errors:
            raise
        raise DeclarationLoadError(f"declaration files under {directory} fail", reading.errors) from None


def _read_file(path: Path) -> object:
    # A file that is absent or not YAML fails as a file that does not validate, so that it is reported with the others.
    try:
        return read_yaml(path)
    except FileNotFoundError:
        failure = PydanticCustomError("declaration_file_missing", "no file {path}", {"path": str(path)})
    except YAMLError as error:
        failure = PydanticCustomError("declaration_yaml", "{error}", {"error": str(error)})
    raise ValidationError.from_exception_data(str(path), [{"type": failure, "loc": (), "input": None}])


def _collect(error: ValidationError, place: Path, reading: DeclarationReading) -> None:
    # A child's failure is reported by the child's own error; what is left is this file's own.
    lines = [line for line in error.errors() if line["type"] != CHILD_FAILED]
    if not lines:
        return
    own = error
    if len(lines) < error.error_count():
        own = ValidationError.from_exception_data(error.title, [_detail(line) for line in lines])
    own.add_note(str(place))
    reading.errors.append(own)


def _detail(line: ErrorDetails) -> InitErrorDetails:
    # A pydantic error is rebuilt from its type and context. Another keeps its rendered message, as pydantic takes the
    # type and template of a custom error only as literals.
    if line["type"] not in _PYDANTIC_ERROR_TYPES:
        failure = PydanticCustomError("declaration_error", "{message}", {"message": line["msg"]})
        return {"type": failure, "loc": line["loc"], "input": line["input"]}
    detail: InitErrorDetails = {"type": line["type"], "loc": line["loc"], "input": line["input"]}
    if "ctx" in line:
        detail["ctx"] = line["ctx"]
    return detail
