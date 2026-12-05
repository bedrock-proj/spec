"""MemberMixin: a part of a declaration file that a path names after `#`, such as a field or a value."""

from pydantic import BaseModel

from bedrock.declaration.content import CONTENT_CONFIG


class MemberMixin(BaseModel):
    model_config = CONTENT_CONFIG

    name: str
