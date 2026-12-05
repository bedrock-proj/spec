"""Source: a declaration file that declares a node, with the document read from it."""

import pathlib
from dataclasses import dataclass

from bedrock.declaration.tree.node import Node


@dataclass(frozen=True)
class Source:
    file: pathlib.Path
    owner: Node
    """The node that placed the file. It differs from the owner of the declaration when an extension adds the file."""
    document: object
    """What the file holds. The elements of an array share one document, without its `array` key."""
