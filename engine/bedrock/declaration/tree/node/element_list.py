"""ElementListMixin: a node that holds elements named in a list file and declared in their own directories."""

import dataclasses
import pathlib
import re
import sys
from collections.abc import Iterator
from typing import ClassVar

from pydantic import TypeAdapter, ValidationError

from bedrock.declaration.document import read_document
from bedrock.declaration.range import Range
from bedrock.declaration.set import Set
from bedrock.declaration.tree.node import Node
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.declaration.array_index import ArrayIndex
from bedrock.declaration.tree.node.declaration.source import Source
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
        placement = self.place_contents(placement)
        listing = self.find_list(placement.directory)
        if listing is not None:
            for listed in _validate_in(_ELEMENT_NAMES, read_document(listing), listing):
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
        document = read_document(file) if file.is_file() else None
        for name, array_index, element_document in self._expand_listed_name(listed, file, document):
            target = element_class.find_merge_target(placement.base, name)
            element = target or element_class(name, self, owner=placement.owner, array_index=array_index)
            if file.is_file():
                element.sources.append(Source(file, placement.owner, element_document))
            elif target is None:
                raise ValueError(f"{listing} lists {listed!r}, but {file} does not exist")
            element.load_contents(dataclasses.replace(placement, directory=folder, base=self.get_element_base(target)))

    @staticmethod
    def _expand_listed_name(
        listed: str, file: pathlib.Path, document: object
    ) -> Iterator[tuple[str, ArrayIndex | None, object]]:
        """Give one element for a plain name, and one element for each value of an array name such as `R{n}`.

        The third value is the document the element declares: the file's, or for an array the one document, without
        its `array` key, that every element shares."""
        variables = _ARRAY_VARIABLE.findall(listed)
        if not variables:
            yield listed, None, document
            return
        if len(variables) != 1:
            raise ValueError(f"the array name {listed!r} has {len(variables)} variables, but an array has one variable")
        if not file.is_file():
            raise ValueError(f"the array {listed!r} has no declaration {file}, so it has no values")
        if not isinstance(document, dict):
            raise ValueError(f"the array {listed!r} needs {file} to be a mapping, but it holds {document!r}")
        array = _validate_in(_ARRAY, document.get("array"), file, "array")
        shared = {key: value for key, value in document.items() if key != "array"}
        if list(array) != variables:
            raise ValueError(f"{file} has array variables {list(array)}, but its name {listed!r} uses {variables}")
        [variable] = variables
        if any(isinstance(item, Range) and item.end is None for item in array[variable].root):
            raise ValueError(f"the array {variable!r} in {file} has a range without an end")
        values = [value for run in array[variable].select(_NON_NEGATIVE) for value in run]
        for value in values:
            yield listed.replace(f"{{{variable}}}", str(value)), ArrayIndex(variable, value, values[0]), shared


def _validate_in[T](adapter: TypeAdapter[T], value: object, file: pathlib.Path, key: str | None = None) -> T:
    """`value`, read from `file` (under `key`), validated. The error names where the value came from."""
    try:
        return adapter.validate_python(value)
    except ValidationError as error:
        place = f"{file}" if key is None else f"the {key!r} key of {file}"
        raise ValueError(f"{place}: {error}") from error
