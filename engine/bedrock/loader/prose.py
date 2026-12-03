"""Prose files: the .tex files beside a declaration's own file that its prose fields name."""

from __future__ import annotations

from pathlib import PurePosixPath

from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext


def bind_prose(context: LoadContext, entity: Entity, directory: str, relative: str) -> None:
    """The files each prose field names, each <name>.tex beside the declaration's own file."""
    names = [name for field in entity.prose_fields for name in getattr(entity, field)]
    if len(set(names)) != len(names):
        raise LoadError(f"{relative}: prose names a file twice")
    for field in entity.prose_fields:
        files = tuple(f"{directory}/{name}.tex" for name in getattr(entity, field))
        for file in files:
            if not context.exists(file):
                raise LoadError(f"{relative}: {field} names {PurePosixPath(file).stem}, but {file} does not exist")
        entity._prose_files[field] = files


def check_prose(context: LoadContext) -> None:
    """Only a declaration with a file of its own has prose; an element inside a file has a description only."""
    for entity in context.registry:
        if any(getattr(entity, field) and not entity.prose_files_of(field) for field in entity.prose_fields):
            raise LoadError(f"{entity.path}: only a declaration with a file of its own has prose")
