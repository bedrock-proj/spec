"""The thread-local storage tables: the relocations of each TLS model, the thread control block, the TLS descriptor and
the relaxation of its sequences.
"""

from __future__ import annotations

from bedrock.elf.abi import ElfSpec
from bedrock.elf.document.slot_list import slots
from bedrock.elf.tls import ThreadControlBlock, TlsDescriptor, TlsModels
from bedrock.generator.document import Render
from bedrock.generator.latex import code, escape


def models(render: Render, models: TlsModels) -> str:
    rows = [(escape(model.name), [ref.get() for ref in model.relocations]) for model in models.models]
    return render.template("tls_models.tex.j2", models=models, rows=rows)


def descriptor(render: Render, descriptor: TlsDescriptor) -> str:
    return slots(render, descriptor, "TLS Descriptor", False)


def tcb(render: Render, tcb: ThreadControlBlock) -> str:
    return slots(render, tcb, "Thread Control Block", False)


def relaxation(render: Render, descriptor: TlsDescriptor, spec: ElfSpec) -> str:
    rows = []
    for sequence in descriptor.sequences:
        relaxed = sequence.relax(spec.owner.assembler, descriptor.path)
        assert sequence.descriptor.relocation is not None and sequence.relaxed.relocation is not None
        rows.append(
            (
                sequence.descriptor.relocation.get(),
                f"{code(sequence.descriptor.assembly)}, {code(sequence.call.assembly)}",
                relaxed.length,
                code(relaxed.statement),
                sequence.relaxed.relocation.get(),
            )
        )
    return render.template("tls_relaxation.tex.j2", rows=rows)
