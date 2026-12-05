"""ISA Programmer's Reference Manual document assembly and fragment rendering (D8, D9, Contract 2)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path as FsPath
from typing import Any

from markupsafe import Markup

from bedrock.chapter import Chapter
from bedrock.cpuid.header import SELECTOR
from bedrock.declaration.error import LoadError
from bedrock.declaration.prose import ProseRef
from bedrock.declaration.tex_text import TexText
from bedrock.latex.build import BuildError  # noqa: F401 - re-exported for document tests/CLI callers
from bedrock.latex.command import select_chapters as select_by_chapter_name
from bedrock.latex.environment import latex_environment
from bedrock.latex.fragment import FragmentExpander
from bedrock.layout import header_spans
from bedrock.opcode_space import bit_segments, byte_segments
from bedrock.role import Role
from bedrock.specification import Isa
from bedrock.template import TemplateResolver
from bedrock.unit import Unit

TEMPLATE_ROOT = FsPath(__file__).parent
INSTRUCTION_REFERENCE = "instruction_reference"


@dataclass(frozen=True)
class AssembledPart:
    """One chapter `.tex` file paired with its owning `Unit` and optional first-appearance unit anchor."""

    chapter: Chapter
    unit: Unit
    unit_anchor: bool


@dataclass(frozen=True)
class AssembledChapter:
    """One manual chapter assembled across base and matching-slug extension parts."""

    slug: str
    parts: tuple[AssembledPart, ...]


def template_roots(isa: Isa) -> tuple[tuple[str, FsPath], ...]:
    """Return `(package_prefix, doc_template_dir)` pairs ordered extensions-first then base (D8)."""
    roots: list[tuple[str, FsPath]] = []
    for unit in isa.units.elements:
        if unit.is_base:
            continue
        doc_dir = isa.root / unit.root_dir / "engine" / "bedrock" / unit.package_name / "document"
        if doc_dir.is_dir():
            roots.append((f"bedrock.{unit.package_name}", doc_dir))
            roots.append(("bedrock", doc_dir))
    roots.append(("bedrock", TEMPLATE_ROOT))
    return tuple(roots)


def assemble_chapters(isa: Isa) -> tuple[AssembledChapter, ...]:
    """Assemble base chapters in listing order with extension parts joined by matching slug."""
    chapters: list[tuple[str, list[AssembledPart]]] = []
    by_slug: dict[str, list[AssembledPart]] = {}
    for unit in isa.units.elements:
        unit_chapters = isa.unit_chapters(unit)
        for index, chapter in enumerate(unit_chapters):
            part = AssembledPart(chapter=chapter, unit=unit, unit_anchor=(index == 0 and not unit.is_base))
            if unit.is_base:
                parts = [part]
                by_slug[chapter.slug] = parts
                chapters.append((chapter.slug, parts))
            elif chapter.slug in by_slug:
                by_slug[chapter.slug].append(part)
            else:
                chapters.append((chapter.slug, [part]))
    return tuple(AssembledChapter(slug=slug, parts=tuple(parts)) for slug, parts in chapters)


def chosen_instructions(isa: Isa, names: Sequence[str]) -> frozenset[str]:
    """Validate and return the requested instruction mnemonic names (`--instruction`)."""
    known = {inst.identity for inst in isa.instructions()}
    unknown = [name for name in names if name not in known]
    if unknown:
        raise LoadError(f"no instruction {', '.join(unknown)}")
    return frozenset(names)


def select_chapters(
    assembled: tuple[AssembledChapter, ...],
    isa: Isa,
    chapters: Sequence[str],
    chosen: frozenset[str] | None,
) -> tuple[AssembledChapter, ...]:
    """Filter assembled chapters by `--chapter` slugs/paths and `--instruction` names."""
    if not chapters and chosen is None:
        return assembled

    chapter_filter = list(chapters)
    if chosen is not None and INSTRUCTION_REFERENCE not in chapter_filter:
        chapter_filter.append(INSTRUCTION_REFERENCE)

    primary_by_chapter = {item.parts[0].chapter.path: item for item in assembled}
    selected_primaries = select_by_chapter_name(
        [item.parts[0].chapter for item in assembled],
        chapter_filter,
        root=isa.root,
    )
    selected = tuple(primary_by_chapter[ch.path] for ch in selected_primaries)
    if chosen is None:
        return selected

    active_units = {
        unit.path
        for unit in isa.units.elements
        if unit.is_base or any(inst.identity in chosen for inst in isa.unit_instructions(unit))
    }
    filtered: list[AssembledChapter] = []
    for item in selected:
        if item.slug != INSTRUCTION_REFERENCE:
            filtered.append(item)
            continue
        filtered.append(
            AssembledChapter(
                slug=item.slug,
                parts=tuple(part for part in item.parts if part.unit.path in active_units),
            )
        )
    return tuple(filtered)


def _title_words(value: object) -> str:
    return " ".join("-".join(part[:1].upper() + part[1:] for part in word.split("-")) for word in str(value).split(" "))


def _hex_fmt(value: object, digits: int = 0) -> str:
    num = int(str(value)) if not isinstance(value, int) else value
    return f"0x{num:0{digits}X}" if digits else f"0x{num:X}"


def _bin_fmt(value: object, width: int) -> str:
    num = int(str(value)) if not isinstance(value, int) else value
    return format(num, f"0{width}b")


def _binary_size(count: object) -> str:
    value = int(str(count)) if not isinstance(count, int) else count
    units = ("bytes", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")
    idx = 0
    while value >= 1024 and value % 1024 == 0 and idx + 1 < len(units):
        value //= 1024
        idx += 1
    return f"{value} {units[idx]}"


def _digit_groups(value: object) -> tuple[str, ...]:
    return tuple(f"{int(str(value)):,}".split(","))


def render_document(
    isa: Isa,
    *,
    chapters: Sequence[str] = (),
    instructions: Sequence[str] = (),
) -> str:
    """Render the full or filtered ISA Programmer's Reference Manual LaTeX source."""
    chosen = chosen_instructions(isa, instructions) if instructions else None
    env = latex_environment([TEMPLATE_ROOT])
    env.filters["title_words"] = _title_words
    env.filters["hex"] = _hex_fmt
    env.filters["bin"] = _bin_fmt
    env.filters["binary_size"] = _binary_size
    env.filters["digit_groups"] = _digit_groups

    resolver = TemplateResolver(env, template_roots(isa), extension=".tex.j2")
    ctx: dict[str, Any] = {}
    expander: FragmentExpander

    def expand_prose_refs(refs: tuple[ProseRef, ...]) -> tuple[Markup, ...]:
        rendered: list[Markup] = []
        for prose_ref in refs:
            where = (
                prose_ref.file.relative_to(isa.root).as_posix()
                if prose_ref.file.is_relative_to(isa.root)
                else prose_ref.file.as_posix()
            )
            rendered.append(expander.expand(prose_ref.file.read_text(encoding="utf-8"), where))
        return tuple(rendered)

    def call_hooks(target: object, macro_name: str) -> tuple[Markup, ...]:
        return tuple(Markup(str(macro(target))) for macro in resolver.resolve_all(target, macro_name, context=ctx))

    def call_first_macro(target: object, macro_name: str) -> Markup:
        macros = resolver.resolve_all(target, macro_name, context=ctx)
        if not macros:
            raise LoadError(f"no template macro {macro_name!r} for {type(target).__qualname__}")
        return Markup(str(macros[0](target)))

    def ref_fn(path: object, shown: str | None = None, where: str = "<template>") -> Markup:
        return expander.render_reference(str(path), shown, where)

    def prose_fn(entity: Any) -> tuple[Markup, ...]:
        return expander.render_prose(entity)

    def expand_fn(text: str, where: str = "<template>") -> Markup:
        return expander.expand(text, where)

    def as_tex_text(value: str) -> TexText:
        return TexText(value)

    ctx.update(
        {
            "isa": isa,
            "Role": Role,
            "chosen": chosen,
            "words": isa.instruction_words(),
            "ref": ref_fn,
            "prose": prose_fn,
            "prose_refs": expand_prose_refs,
            "expand": expand_fn,
            "hooks": call_hooks,
            "first_macro": call_first_macro,
            "tex_text": as_tex_text,
            "cpuid_selector_spans": header_spans(SELECTOR, isa.word_bits),
            "header_spans": header_spans,
            "bit_segments": bit_segments,
            "byte_segments": byte_segments,
            "added_units": isa.added_entity_units(),
        }
    )

    env.globals.update(ctx)
    expander = FragmentExpander(isa, resolver, anchored=frozenset(isa.entities), context=ctx)

    selected = select_chapters(assemble_chapters(isa), isa, chapters, chosen)
    rendered_chapters = [
        [
            (
                part.unit.path if part.unit_anchor else None,
                expander.expand(part.chapter.text(), part.chapter.source_file),
            )
            for part in chapter.parts
        ]
        for chapter in selected
    ]
    main_template = env.get_template("main.tex.j2")
    return main_template.render(chapters=rendered_chapters, **ctx)


def write_document(
    isa: Isa,
    output_dir: FsPath,
    *,
    chapters: Sequence[str] = (),
    instructions: Sequence[str] = (),
) -> FsPath:
    """Write `main.tex` into `output_dir` and return its path."""
    output_dir.mkdir(parents=True, exist_ok=True)
    main_tex = output_dir / "main.tex"
    main_tex.write_text(render_document(isa, chapters=chapters, instructions=instructions), encoding="utf-8")
    return main_tex
