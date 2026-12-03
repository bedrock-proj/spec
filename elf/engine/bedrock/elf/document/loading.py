"""The program loading tables: the entry point rules, the segment permissions, the processor section flags and the
program entry state.
"""

from __future__ import annotations

from bedrock.elf.loading import ENTRY_MEANINGS, EntryPointRules, EntryState, SectionFlags, SegmentPermissions
from bedrock.generator.document import Render
from bedrock.generator.latex import code, escape

IMAGES = {"executable": "executable", "shared_object": "shared object", None: "any"}


def entry_point(render: Render, rules: EntryPointRules) -> str:
    rows = [(code(rule.type), IMAGES[rule.image], ENTRY_MEANINGS[rule.kind]) for rule in rules.rules]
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


def entry_state(render: Render, state: EntryState) -> str:
    pc, stack = state.pc.target.get(), state.stack.target.get()
    rows = [
        ("Entry PC", rf"{code(pc.name)} is the run-time \texttt{{e\_entry}}"),
        ("Entry stack", f"{code(stack.name)}, {state.stack.align}-byte aligned, readable and writable"),
        ("Segment contexts", ", ".join(code(ref.get().name) for ref in state.segments)),
        ("TLS base", code(state.tls_base.get().name)),
        ("Readiness", escape(state.readiness)),
        ("Cleared state", ", ".join(code(ref.get().name) for ref in state.cleared)),
        ("Stack payload", escape(state.stack_payload)),
    ]
    return render.template("entry_state.tex.j2", state=state, rows=rows)
