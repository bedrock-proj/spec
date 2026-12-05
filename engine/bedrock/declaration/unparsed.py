"""Unparsed: the transitional content model of a declaration kind that has no model yet."""

from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG


class Unparsed(BaseModel):
    """The documents of a declaration as they were read, kept in order. It makes no members and no references."""

    model_config = CONTENT_CONFIG

    documents: tuple[object, ...]
