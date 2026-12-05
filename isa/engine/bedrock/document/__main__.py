"""CLI entry point: `python3 -m bedrock.document <spec_root> <output_dir> [--chapter ...] [--instruction ...]`."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from bedrock.document import write_document
from bedrock.latex.command import add_document_arguments, build_document
from bedrock.specification import load_isa


def main(argv: Sequence[str] | None = None) -> int:
    """Load the ISA specification, render `main.tex`, and build or preview the reference PDF."""
    parser = argparse.ArgumentParser(
        prog="python -m bedrock.document", description="Build Bedrock ISA Reference Manual"
    )
    add_document_arguments(parser)
    parser.add_argument(
        "--instruction",
        dest="instructions",
        action="append",
        default=[],
        help="Include only the named instruction(s) in Instruction Reference (preview mode)",
    )
    args = parser.parse_args(argv)
    spec_root = args.spec_root.resolve()
    output_dir = args.output_dir.resolve()
    isa = load_isa(spec_root)
    main_tex = write_document(isa, output_dir, chapters=args.chapters, instructions=args.instructions)
    print(build_document(main_tex, spec_root / "style", args.chapters, args.instructions))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
