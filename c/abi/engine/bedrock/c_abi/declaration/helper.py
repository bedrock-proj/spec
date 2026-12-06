"""`helper.yaml` under `helpers/<name>/`: one run-time helper function."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString


class RuntimeHelperDeclaration(DirectoryDeclaration):
    """A helper that compiled code calls for an operation, with its C parameter and return types by name."""

    FILE = "helper.yaml"

    description: LatexString
    operator: Literal[
        "add",
        "convert",
        "divide",
        "equal",
        "greater",
        "greater_equal",
        "less",
        "less_equal",
        "multiply",
        "not_equal",
        "remainder",
        "shift_left",
        "shift_right_arithmetic",
        "shift_right_logical",
        "subtract",
        "unordered",
    ]
    returns: str
    parameters: Sequence[str]
