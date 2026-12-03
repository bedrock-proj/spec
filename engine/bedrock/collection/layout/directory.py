from __future__ import annotations

from dataclasses import dataclass

from bedrock.collection.layout import CollectionLayout
from bedrock.path import child_path


@dataclass(frozen=True)
class DirectoryLayout(CollectionLayout):
    """A member directory per member: <directory>/<listing>.yaml lists the member directories in order, and each
    holds <element>.yaml. directory is relative to the owner's directory and may be empty. A collection that is not
    required may have no listing.
    """

    directory: str
    listing: str
    element: str
    required: bool = True

    def member_path(self, path: str, name: str) -> str:
        return child_path(path, name)

    def root(self, owner_directory: str) -> str:
        return f"{owner_directory}/{self.directory}" if self.directory else owner_directory

    def listing_file(self, owner_directory: str) -> str:
        return f"{self.root(owner_directory)}/{self.listing}.yaml"

    def member_file(self, owner_directory: str, item: str) -> tuple[str, str]:
        """The member directory of a listed item and the element file in it."""
        directory = f"{self.root(owner_directory)}/{item}"
        return directory, f"{directory}/{self.element}.yaml"
