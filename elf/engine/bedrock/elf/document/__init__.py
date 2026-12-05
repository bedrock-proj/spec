"""The ELF ABI document: its chapters in elf/chapters/chapter.yaml order with the fragments of its declarations
(D8, D10, Contract 2).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path as FsPath
from typing import Any

from markupsafe import Markup

from bedrock.declaration.entity import Entity
from bedrock.declaration.path import Path
from bedrock.elf.relocation.calculation import VOCABULARY
from bedrock.elf.specification import ElfAbi
from bedrock.latex.command import select_chapters
from bedrock.latex.environment import latex_environment
from bedrock.latex.fragment import FragmentExpander
from bedrock.template import TemplateResolver

TEMPLATE_ROOT = FsPath(__file__).parent


def render_document(elf: ElfAbi, *, chapters: Sequence[str] = ()) -> str:
    """The LaTeX source of the ELF ABI document, or of the named chapters only. A reference to an ISA declaration shows
    its name without a link, since the document has no anchor for it.
    """
    env = latex_environment([TEMPLATE_ROOT])
    resolver = TemplateResolver(env, (("bedrock.elf", TEMPLATE_ROOT), ("bedrock", TEMPLATE_ROOT)), extension=".tex.j2")
    expander: FragmentExpander

    def ref(path: Path) -> Markup:
        return expander.render_reference(str(path), None, "<template>")

    def prose(entity: Entity) -> tuple[Markup, ...]:
        return expander.render_prose(entity)

    macros: dict[tuple[type[Any], str], Callable[..., Any]] = {}

    def write(item: object, macro: str, *arguments: object) -> Markup:
        """The macro of the kind of item (D8): the one that the template of the nearest type of item defines."""
        key = (type(item), macro)
        if key not in macros:
            macros[key] = resolver.resolve(item, macro, context=context)
        return Markup(str(macros[key](item, *arguments)))

    context: dict[str, Any] = {"elf": elf, "calculation_words": VOCABULARY, "ref": ref, "prose": prose, "write": write}
    env.globals.update(context)
    expander = FragmentExpander(elf, resolver, anchored=elf.own(), context=context)
    selected = select_chapters(elf.chapters.elements, chapters, root=elf.root)
    bodies = [expander.expand(chapter.text(), chapter.source_file) for chapter in selected]
    return env.get_template("main.tex.j2").render(chapters=bodies)


def write_document(elf: ElfAbi, output_dir: FsPath, *, chapters: Sequence[str] = ()) -> FsPath:
    """Write main.tex of the document into output_dir and return its path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    main_tex = output_dir / "main.tex"
    main_tex.write_text(render_document(elf, chapters=chapters), encoding="utf-8")
    return main_tex
