"""The text of a reference, as YAML writes it with the `!ref` tag."""

from dataclasses import dataclass
from typing import ClassVar, cast

from ruamel.yaml.constructor import BaseConstructor, ConstructorError
from ruamel.yaml.nodes import Node, ScalarNode


# Not a `str`: a strict `str` place takes a subclass of `str` as plain text, so a tagged value in a text place would
# pass. As its own class, it is rejected everywhere but a reference place.
@dataclass(frozen=True, slots=True)
class TaggedSpecificationReference:
    """The text after `!ref`. `SpecificationReferenceDeclaration` parses it."""

    yaml_tag: ClassVar[str] = "!ref"

    text: str

    @classmethod
    def from_yaml(cls, constructor: BaseConstructor, node: Node) -> "TaggedSpecificationReference":
        """Read a tagged scalar. A tagged mapping or list is an error."""
        # ruamel.yaml leaves its node attributes unannotated.
        mark = cast(object, node.start_mark)  # pyright: ignore[reportUnknownMemberType]
        if not isinstance(node, ScalarNode):
            raise ConstructorError(None, None, f"`{cls.yaml_tag}` tags a string, not a mapping or a list", mark)
        return cls(cast(str, node.value))  # pyright: ignore[reportUnknownMemberType]
