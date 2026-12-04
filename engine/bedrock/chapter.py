"""Chapter prose collection (`chapters/chapter.yaml` + `<slug>/chapter.tex`)."""

from __future__ import annotations

from pathlib import Path as FsPath

from pydantic import Field

from bedrock.declaration.collection import Collection
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.key.name import Name
from bedrock.declaration.path import Path
from bedrock.declaration.specification import read_listing


class Chapter(Entity):
    """One chapter prose unit identified by slug and backed by `chapter.tex` (U-022)."""

    slug: str = Field(min_length=1)
    file: FsPath

    def text(self) -> str:
        """Read the chapter LaTeX prose content."""
        return self.file.read_text(encoding="utf-8")


def load_chapters(root: FsPath, directory: str, owner_path: Path) -> Collection[Name, Chapter]:
    """Load `chapters/chapter.yaml` under directory if present; return empty Collection otherwise."""
    collection_path = owner_path.child("chapters")
    collection: Collection[Name, Chapter] = Collection(collection_path, Chapter)
    listing_rel = f"{directory}/chapters/chapter.yaml"
    if not (root / listing_rel).is_file():
        return collection

    for slug in read_listing(root, listing_rel):
        chapter_rel = f"{directory}/chapters/{slug}/chapter.tex"
        chapter_file = root / chapter_rel
        if not chapter_file.is_file():
            raise LoadError(
                f"chapter file {chapter_rel} does not exist",
                path=str(collection_path.child(slug)),
                file=listing_rel,
            )
        chapter = Chapter(name=slug, slug=slug, file=chapter_file)
        chapter.bind_location(collection_path.child(slug), chapter_rel, owner_path)
        collection.add(chapter, Name(slug))

    return collection
