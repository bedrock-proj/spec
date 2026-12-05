"""python3 -m bedrock.elf.document <spec root> <output directory> [--chapter NAME ...]: writes main.tex and builds the
ELF ABI document. With --chapter, the document holds only those chapters and one LaTeX run builds it, for a quick look.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from bedrock.elf.document import write_document
from bedrock.elf.specification import load_elf
from bedrock.latex.command import add_document_arguments, build_document
from bedrock.specification import load_isa


def main(argv: Sequence[str] | None = None) -> int:
    """Load the ISA and the ELF ABI, write main.tex, and build or preview the PDF."""
    parser = argparse.ArgumentParser(prog="python3 -m bedrock.elf.document", description="Build the Bedrock ELF ABI")
    add_document_arguments(parser)
    args = parser.parse_args(argv)
    spec_root = args.spec_root.resolve()
    elf = load_elf(spec_root, load_isa(spec_root))
    main_tex = write_document(elf, args.output_dir.resolve(), chapters=args.chapters)
    print(build_document(main_tex, spec_root / "style", args.chapters))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
