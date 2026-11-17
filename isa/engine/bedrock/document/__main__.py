"""python -m bedrock.document <spec root> <output directory>: writes main.tex and builds the PDF."""

from __future__ import annotations

import sys
from pathlib import Path

from bedrock.document import TEMPLATES, fragments, lookup, reference
from bedrock.generator import TEMPLATES as COMMON_TEMPLATES
from bedrock.generator.build import build
from bedrock.generator.document import Render, write
from bedrock.generator.latex import environment
from bedrock.isa import load_isa


def main(arguments: list[str]) -> int:
    if len(arguments) != 2:
        print("usage: python -m bedrock.document <spec root> <output directory>", file=sys.stderr)
        return 2
    root, output = Path(arguments[0]).resolve(), Path(arguments[1]).resolve()
    spec = load_isa(root)
    render = Render(
        root, environment([TEMPLATES, COMMON_TEMPLATES]), list(spec.registry), lookup(spec), fragments(spec)
    )
    main_tex = write(reference(spec, root), render, output)
    print(build(main_tex, root / "style"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
