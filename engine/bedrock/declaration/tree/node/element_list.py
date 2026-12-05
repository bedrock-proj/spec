"""ElementListMixin: a node that holds elements named in a list file and declared in their own directories."""

import dataclasses
import pathlib
import re
import sys
from collections.abc import Iterator
from typing import ClassVar

from pydantic import TypeAdapter
from ruamel.yaml import YAML

from bedrock.declaration.range import Range
from bedrock.declaration.set import Set
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.array_index import ArrayIndex
from bedrock.declaration.tree.placement import Placement

_ELEMENT_NAMES = TypeAdapter(list[str], config={"strict": True})
_ARRAY = TypeAdapter(dict[str, Set[int]], config={"strict": True})
_ARRAY_VARIABLE = re.compile(r"\{([a-z]+)\}")
_NON_NEGATIVE = range(sys.maxsize)


class ElementListMixin(Node):
    list_file: ClassVar[str]
    """The list in this node's directory. Each name listed has a directory `<name>/` that holds `<element file>`."""
    element: ClassVar[type[DeclarationNode]]

    @classmethod
    def find_list(cls, directory: pathlib.Path) -> pathlib.Path | None:
        listing = directory / cls.list_file
        return listing if listing.is_file() else None

    def load_contents(self, placement: Placement) -> None:
        """Add the elements that the directory lists, if it has a list, then what else the directory declares."""
        listing = self.find_list(placement.directory)
        if listing is not None:
            for listed in _ELEMENT_NAMES.validate_python(YAML(typ="safe").load(listing)):
                self._load_listed(placement, listing, listed)
        super().load_contents(placement)

    def get_element_class(self, folder: pathlib.Path) -> type[DeclarationNode]:
        """The node class of the element declared in `folder`."""
        return self.element

    def get_element_base(self, target: DeclarationNode | None) -> Node | None:
        """The base that an element loads against: the base declaration it adds to, if any."""
        return target

    def _load_listed(self, placement: Placement, listing: pathlib.Path, listed: str) -> None:
        folder = placement.directory / listed
        element_class = self.get_element_class(folder)
        file = folder / element_class.file_name
        for name, array_index in self._expand_listed_name(listed, file):
            target = element_class.find_merge_target(placement.base, name)
            element = target or element_class(name, self, owner=placement.owner, array_index=array_index)
            if file.is_file():
                element.sources.append(file)
            elif target is None:
                raise ValueError(f"{listing} lists {listed!r}, but {file} does not exist")
            element.load_contents(dataclasses.replace(placement, directory=folder, base=self.get_element_base(target)))

    @staticmethod
    def _expand_listed_name(listed: str, file: pathlib.Path) -> Iterator[tuple[str, ArrayIndex | None]]:
        """Give one element for a plain name, and one element for each value of an array name such as `R{n}`."""
        variables = _ARRAY_VARIABLE.findall(listed)
        if not variables:
            yield listed, None
            return
        if len(variables) != 1:
            raise ValueError(f"the array name {listed!r} has {len(variables)} variables, but an array has one variable")
        if not file.is_file():
            raise ValueError(f"the array {listed!r} has no declaration {file}, so it has no values")
        array = _ARRAY.validate_python(YAML(typ="safe").load(file).get("array"))
        if list(array) != variables:
            raise ValueError(f"{file} has array variables {list(array)}, but its name {listed!r} uses {variables}")
        [variable] = variables
        if any(isinstance(item, Range) and item.end is None for item in array[variable].root):
            raise ValueError(f"the array {variable!r} in {file} has a range without an end")
        values = [value for run in array[variable].select(_NON_NEGATIVE) for value in run]
        for value in values:
            yield listed.replace(f"{{{variable}}}", str(value)), ArrayIndex(variable, value, values[0])
