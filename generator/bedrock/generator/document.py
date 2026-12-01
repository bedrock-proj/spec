"""A document: chapter prose in order, with each fragment call replaced by what its fragment renders."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from jinja2 import Environment

from bedrock.entity import IDENTIFIER, Entity
from bedrock.errors import LoadError
from bedrock.generator import Fragment, Lookup
from bedrock.generator.latex import escape, label

CALL = re.compile(r"\\BedrockFragment\{([^{}]*)\}\{([^{}]*)\}")
# \BedrockRef{<path>} or \BedrockRef[<shown text>]{<path>}: a link to a declaration in prose.
REF = re.compile(r"\\BedrockRef(?:\[([^\]]*)\])?\{([^{}]*)\}")


@dataclass
class Render:
    """What a fragment renders with: the spec root its prose files are relative to, the templates, every declaration,
    the lookup of fragment paths and the fragments.
    """

    root: Path
    env: Environment
    entities: list[Entity]
    lookup: Lookup
    fragments: list[Fragment]
    # The name of the extension that declares each declaration an extension adds to another unit's, by path.
    extensions: dict[str, str] = field(default_factory=dict)
    calls: list[str] = field(default_factory=list)
    # Each prose file and the declaration that names it in prose:.
    owners: dict[str, Entity] = field(init=False)

    def __post_init__(self) -> None:
        self.owners = {file: entity for entity in self.entities for file in entity.named_prose_files}

    def template(self, name: str, **context: Any) -> str:
        return self.env.get_template(name).render(render=self, **context)

    def prose(self, entity: Entity, field: str = "prose") -> list[str]:
        """The files that a prose field of the declaration names, with their own fragment calls expanded."""
        return [self.expand((self.root / file).read_text(), file) for file in entity.prose_files_of(field)]

    def expand(self, text: str, where: str) -> str:
        text = REF.sub(lambda match: self.reference(match.group(2), match.group(1), where), text)
        return CALL.sub(lambda match: self.fragment(match.group(1), match.group(2), where), text)

    def reference(self, path: str, shown: str | None, where: str) -> str:
        """A link to the declaration at path, shown as its name (an identifier in typewriter, a name in words as it
        is) or as shown. An element inside a declaration's file shows as <owner>.<element> when the owner's name is
        architectural, and as <element> when the owner's name is in words or when the reference is in the owner's own
        prose (the file where names in prose:).
        """
        found = self.lookup(path)
        if found is None or not isinstance(found[0], Entity):
            raise LoadError(f"{where}: \\BedrockRef names {path}, which no declaration has")
        entity = found[0]
        if shown is None:
            if "#" in path:
                inside = path.split("#", 1)[1]
                found_owner = self.lookup(path.rsplit(".", 1)[0] if "." in inside else path.split("#")[0])
                owner = found_owner[0] if found_owner is not None else None
                own = owner is self.owners.get(where)
                prefix = owner.name if isinstance(owner, Entity) and owner.identifier is None and not own else ""
                shown = escape(f"{prefix}.{entity.name}" if prefix else entity.name)
            else:
                shown = escape(entity.name)
            if IDENTIFIER.fullmatch(entity.name):
                shown = f"\\texttt{{{shown}}}"
        return f"\\BedrockLink{{{label(path)}}}{{{shown}}}"

    def fragment(self, path: str, name: str, where: str) -> str:
        found = self.lookup(path)
        if found is None:
            raise LoadError(f"{where}: \\BedrockFragment names {path}, which no declaration or collection has")
        target, tag = found
        chosen = [fragment for fragment in self.fragments if fragment.name == name and fragment.matches(target, tag)]
        if not chosen:
            raise LoadError(f"{where}: {path} has no fragment {name!r}")
        self.calls.append(f"{path} {name}")
        return chosen[0].render(self, target)


def anchor(render: Render, entity: Entity) -> str:
    """The link label of a declaration, placed where its prose describes it."""
    return f"\\BedrockAnchor{{{label(entity.path)}}}"


ANCHOR = Fragment(Entity, "anchor", anchor)


@dataclass(frozen=True)
class Document:
    """A document's title lines and its chapters in order. A chapter is its prose files, relative to the spec root: the
    first holds the chapter heading and each other one joins it as a part. anchors gives a file the link label that
    its first line (its heading) defines.
    """

    title: str
    running_title: str
    chapters: list[list[str]]
    anchors: dict[str, str] = field(default_factory=dict)

    def only(self, names: list[str]) -> Document:
        """The document with only the named chapters. A name is the directory of a chapter file, by its name or by
        its path from the spec root, and selects the whole chapter that the file is in. A name whose directories are in
        more than one chapter must be given as a path.
        """
        chosen: list[int] = []
        for name in names:
            found = sorted(
                {
                    number
                    for number, files in enumerate(self.chapters)
                    for file in files
                    if name in (Path(file).parent.name, str(Path(file).parent))
                }
            )
            if not found:
                listed = ", ".join(str(Path(file).parent) for files in self.chapters for file in files)
                raise LoadError(f"no chapter {name!r}; chapters are {listed}")
            if len(found) > 1:
                where = ", ".join(str(Path(self.chapters[number][0]).parent) for number in found)
                raise LoadError(f"chapter {name!r} names {where}; give a path")
            chosen.append(found[0])
        return replace(self, chapters=[files for number, files in enumerate(self.chapters) if number in chosen])


def write(document: Document, render: Render, output: Path) -> Path:
    """main.tex in output: the document template around the expanded chapters."""
    chapters = [
        "\n\n".join(
            _anchored(render.expand((render.root / file).read_text(), file), document.anchors.get(file))
            for file in files
        )
        for files in document.chapters
    ]
    output.mkdir(parents=True, exist_ok=True)
    main = output / "main.tex"
    main.write_text(render.template("document.tex.j2", document=document, chapters=chapters))
    return main


def _anchored(text: str, anchor: str | None) -> str:
    if anchor is None:
        return text
    heading, _, rest = text.partition("\n")
    return f"{heading}\\BedrockAnchor{{{anchor}}}%\n{rest}"
