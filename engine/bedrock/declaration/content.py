"""The parsing of declaration contents: every content model rejects unknown keys and coerces nothing."""

from pydantic import ConfigDict

CONTENT_CONFIG = ConfigDict(extra="forbid", frozen=True, strict=True)
