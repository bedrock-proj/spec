"""Reading elements: the members a member-directory collection lists."""

from __future__ import annotations

from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.listing import read_listing


def members(context: LoadContext, layout: DirectoryLayout, owner_directory: str) -> list[tuple[str, str]]:
    """(member directory, member file) in listing order. An empty listing lists no members."""
    listing = layout.listing_file(owner_directory)
    found = []
    for item in read_listing(context.root, listing):
        directory, relative = layout.member_file(owner_directory, item)
        if not context.exists(relative):
            raise LoadError(f"{listing}: {relative} for member {item} does not exist")
        found.append((directory, relative))
    return found
