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
    calls: list[str] = field(default_factory=list)

    def template(self, name: str, **context: Any) -> str:
        return self.env.get_template(name).render(render=self, **context)

    def prose(self, entity: Entity) -> list[str]:
        """The declaration's prose files, with their own fragment calls expanded."""
        return [self.expand((self.root / file).read_text(), file) for file in entity.prose_files]

    def expand(self, text: str, where: str) -> str:
        text = REF.sub(lambda match: self.reference(match.group(2), match.group(1), where), text)
        return CALL.sub(lambda match: self.fragment(match.group(1), match.group(2), where), text)

    def reference(self, path: str, shown: str | None, where: str) -> str:
        """A link to the declaration at path, shown as its name (an identifier in typewriter, a name in words as it
        is) or as shown. An element inside a declaration's file shows as <owner>.<element>.
        """
        found = self.lookup(path)
        if found is None or not isinstance(found[0], Entity):
            raise LoadError(f"{where}: \\BedrockRef names {path}, which no declaration has")
        entity = found[0]
        if shown is None:
            if "#" in path:
                inside = path.split("#", 1)[1]
                owner = self.lookup(path.rsplit(".", 1)[0] if "." in inside else path.split("#")[0])
                prefix = owner[0].name if owner is not None and isinstance(owner[0], Entity) else ""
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


@dataclass(frozen=True)
class Document:
    """A document's title lines and its chapter files, relative to the spec root, in order. anchors gives a chapter
    the link label that its first line (the chapter heading) defines.
    """

    title: str
    running_title: str
    chapters: list[str]
    anchors: dict[str, str] = field(default_factory=dict)

    def only(self, names: list[str]) -> Document:
        """The document with only the named chapters. A name is a chapter's directory, by its name or by its path
        from the spec root; a directory name that more than one unit uses must be given as a path.
        """
        directories = {chapter: Path(chapter).parent for chapter in self.chapters}
        chosen = set()
        for name in names:
            found = [chapter for chapter, directory in directories.items() if name in (directory.name, str(directory))]
            if not found:
                raise LoadError(f"no chapter {name!r}; chapters are {', '.join(map(str, directories.values()))}")
            if len(found) > 1:
                raise LoadError(f"chapter {name!r} names {', '.join(str(directories[c]) for c in found)}; give a path")
            chosen.add(found[0])
        return replace(self, chapters=[chapter for chapter in self.chapters if chapter in chosen])


def write(document: Document, render: Render, output: Path) -> Path:
    """main.tex in output: the document template around the expanded chapters."""
    chapters = [
        _anchored(render.expand((render.root / chapter).read_text(), chapter), document.anchors.get(chapter))
        for chapter in document.chapters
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
