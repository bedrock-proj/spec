"""python -m bedrock.elf.document <spec root> <output directory> [--chapter NAME ...]: writes main.tex and builds the
ELF ABI document. With --chapter, the document holds only those chapters and one pdflatex run builds it, for a quick
look.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bedrock.elf.abi import load_elf
from bedrock.elf.document import reference, renderer
from bedrock.generator.build import build, preview
from bedrock.generator.document import write
from bedrock.isa import load_isa


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m bedrock.elf.document")
    parser.add_argument("root", type=Path, help="the spec root")
    parser.add_argument("output", type=Path, help="the output directory")
    parser.add_argument("--chapter", action="append", default=[], help="a chapter directory, by name; repeat for more")
    options = parser.parse_args(arguments)
    root, output = options.root.resolve(), options.output.resolve()
    spec = load_elf(root, load_isa(root))
    document = reference(spec, root)
    if options.chapter:
        document = document.only(options.chapter)
    main_tex = write(document, renderer(spec, root), output)
    print((preview if options.chapter else build)(main_tex, root / "style"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
