"""A list file whose items are read: the directory of each name beside it holds that item's file."""

from collections.abc import Mapping
from typing import Annotated, Generic, TypeVar, cast

from pydantic import GetCoreSchemaHandler, ValidationInfo, model_validator
from pydantic_core import CoreSchema, PydanticCustomError, core_schema

from bedrock.declaration.child import child_type, read_child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.directory_collection import DirectoryCollectionDeclaration

ItemT = TypeVar("ItemT", bound=DirectoryDeclaration, covariant=True)


def _writes_items(data: object) -> bool:
    return isinstance(data, dict) and "items" in cast(dict[str, object], data)


class _Item:
    # The mark of an item: its value is its name, and the item is read at `<name>/` from `ItemT.FILE`.
    def __get_pydantic_core_schema__(self, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        item = child_type(source)

        def read(value: object, info: ValidationInfo) -> object:
            # The collection's before-validator writes each name as its own value.
            name = cast(str, value)
            if name in {"", ".", ".."} or "/" in name:
                raise PydanticCustomError("declaration_item_name", "an item name is one plain path part")
            return read_child(item(), info, name, False)

        return core_schema.with_info_before_validator_function(read, handler(source))


# A module closes this frame with its item type and its list file: `class XCollectionDeclaration(
# GenericItemCollectionDeclaration[X]): FILE = "x.yaml"`.
class GenericItemCollectionDeclaration(DirectoryCollectionDeclaration, Generic[ItemT]):  # noqa: UP046
    """`items` maps each name, in order, to its item."""

    items: Mapping[str, Annotated[ItemT, _Item()]]

    @model_validator(mode="before")
    @classmethod
    def _items(cls, data: object) -> object:
        # This runs before the inherited `_wrap`. The items are never written: each listed name is also its item.
        if isinstance(data, list):
            names = cast(list[object], data)
            return {"names": names, "items": {name: name for name in names if isinstance(name, str)}}
        if _writes_items(data):
            raise ValueError("items are read from their directories, not written")
        return data
