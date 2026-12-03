from __future__ import annotations

from dataclasses import dataclass

from bedrock.collection.layout import CollectionLayout
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.listing import read_listing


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
        return f"{path}/{name}"

    def root(self, owner_directory: str) -> str:
        return f"{owner_directory}/{self.directory}" if self.directory else owner_directory

    def listing_file(self, owner_directory: str) -> str:
        return f"{self.root(owner_directory)}/{self.listing}.yaml"

    def members(self, context: LoadContext, owner_directory: str) -> list[tuple[str, str]]:
        """(member directory, member file) in listing order. An empty listing lists no members."""
        listing = self.listing_file(owner_directory)
        members = []
        for item in read_listing(context.root, listing):
            directory = f"{self.root(owner_directory)}/{item}"
            relative = f"{directory}/{self.element}.yaml"
            if not context.exists(relative):
                raise LoadError(f"{listing}: {relative} for member {item} does not exist")
            members.append((directory, relative))
        return members
