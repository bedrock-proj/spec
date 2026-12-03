"""The program loading tables: the entry point rules, the segment permissions, the processor section flags and the
program entry state.
"""

from __future__ import annotations

from bedrock.elf.loading import (
    EntryPointRules,
    EntryProperty,
    EntryStack,
    EntryState,
    SectionFlags,
    SegmentPermissions,
)
from bedrock.generator.document import Render
from bedrock.generator.latex import code, escape


def entry_point(render: Render, rules: EntryPointRules) -> str:
    rows = [
        (code(rule.type), escape(rules.images[rule.image].description), rules.kinds[rule.kind].description)
        for rule in rules.rules
    ]
    return render.template("entry_point.tex.j2", rules=rules, rows=rows, prose=render.prose(rules))


def permissions(render: Render, permissions: SegmentPermissions) -> str:
    rows = [
        (
            "|".join(code(flag) for flag in mapping.flags),
            code(mapping.am.get().name),
            ", ".join(code(ref.get().name) for ref in mapping.set),
            escape(mapping.description),
        )
        for mapping in permissions.mappings
    ]
    return render.template("segment_permissions.tex.j2", permissions=permissions, rows=rows)


def section_flags(render: Render, flags: SectionFlags) -> str:
    rows = [(code(flag.name), code(f"0x{flag.value:08x}"), escape(flag.description)) for flag in flags.flags]
    return render.template("section_flags.tex.j2", flags=flags, rows=rows)


def _contract(entry: EntryProperty) -> str:
    """The registers of the property, then the stack alignment for the stack, then the description."""
    parts = [", ".join(code(reference.get().name) for reference in entry.held())] if entry.held() else []
    if isinstance(entry, EntryStack):
        parts.append(f"{entry.align}-byte aligned")
    if entry.description is not None:
        parts.append(escape(entry.description))
    return ", ".join(parts)


def entry_state(render: Render, state: EntryState) -> str:
    rows = [(escape(entry.name), _contract(entry)) for entry in state.properties()]
    return render.template("entry_state.tex.j2", state=state, rows=rows)
