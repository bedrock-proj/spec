"""What the instruction pages and the Sail Helpers section show of the Sail model (U-203, U-221, U-222).

The Operation of an instruction is the body of the function in its instruction.sail, from the Sail documentation
bundle, or each function that its forms call when they call more than one (U-245). Its parameters are operand names of
the instruction's Field tables. A helper is a function that a body calls and that the model declares with a
$[sail_helper "<area>"] attribute; the area is the subsection of the Sail Helpers section. A helper entry is its val
line. A helper type is a type of the model that a helper's val names, in the area of the first helper that names it.
Its entry is its definition, or for a type that the model generates from the declarations the head of its
definition and its prose. A helper whose name and signature do not give one result has prose. The prose of a helper
or a helper type is sail_helpers/<name>.tex in the Instruction Reference chapter directory of the unit whose Sail
declares it (the base, for generated Sail).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from bedrock.errors import LoadError
from bedrock.generator.latex import label, literal
from bedrock.instruction import Instruction
from bedrock.isa import IsaSpec
from bedrock.sail.generate import INSTRUCTION_FILE, beside, instruction_functions, sail_instructions
from bedrock.sail.model import Bundle, bundle
from bedrock.unit import Unit

ATTRIBUTE = "sail_helper"
PROSE = "chapters/instruction_reference/sail_helpers/{name}.tex"
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# Quote characters that a typewriter font shows curved unless they are given as these symbols.
_QUOTES = re.compile(r"['`]")


@dataclass(frozen=True)
class HelperUse:
    """A call of a helper in an Operation body: body[start:end] is its name."""

    name: str
    start: int
    end: int


@dataclass(frozen=True)
class Operation:
    """The body of an instruction's Sail function, without its braces and common indentation. calls names every
    function that the body calls; uses places the calls that name the function in the body. A call through an operator
    that an overload of the model resolves names the function only at the overload, so it has no use.
    """

    body: str
    uses: tuple[HelperUse, ...]
    calls: frozenset[str]


@dataclass(frozen=True)
class HelperEntry:
    """A helper (its val line) or a helper type (its definition). prose is the file of its prose, relative to the spec
    root, when it has one.
    """

    name: str
    declaration: str
    is_type: bool
    prose: str | None


@dataclass(frozen=True)
class HelperArea:
    """A subsection of the Sail Helpers section: its helper types, then its helpers, in model order."""

    title: str
    entries: tuple[HelperEntry, ...]


@dataclass(frozen=True)
class Helper:
    """A helper with its area and the helper types its val names, in the order it names them."""

    area: str
    entry: HelperEntry
    types: tuple[HelperEntry, ...]


@dataclass(frozen=True)
class SailReference:
    """The Operation of each instruction with an instruction.sail, by instruction path, and every helper, in the order
    of its area and then in model order.
    """

    operations: dict[str, Operation]
    helpers: tuple[Helper, ...]

    def areas(self, operations: Iterable[Operation]) -> tuple[HelperArea, ...]:
        """The Sail Helpers areas of the helpers that the operations call. A helper type is in the area of the first
        of those helpers that names it.
        """
        called = {name for operation in operations for name in operation.calls}
        shown_types: set[str] = set()
        helpers: dict[str, list[HelperEntry]] = {}
        named: dict[str, list[HelperEntry]] = {}
        for helper in self.helpers:
            if helper.entry.name not in called:
                continue
            helpers.setdefault(helper.area, []).append(helper.entry)
            for found in helper.types:
                if found.name not in shown_types:
                    shown_types.add(found.name)
                    named.setdefault(helper.area, []).append(found)
        return tuple(HelperArea(area, (*named.get(area, []), *entries)) for area, entries in helpers.items())


def helper_label(name: str) -> str:
    """The link label of the Sail Helpers entry of a helper."""
    return label(f"sail/{name}")


def code(text: str, links: Iterable[tuple[int, int, str]] = ()) -> str:
    """Sail source as the lines of a BedrockCode block: each character as written, the indentation of each line kept,
    and each (start, end, label) of links a link on text[start:end].
    """
    marks = sorted(links)
    pieces: list[str] = []
    position = 0
    for start, end, target in marks:
        pieces += [literal(text[position:start]), f"\\BedrockLink{{{target}}}{{{literal(text[start:end])}}}"]
        position = end
    pieces.append(literal(text[position:]))
    lines = []
    for line in "".join(pieces).split("\n"):
        body = line.lstrip(" ")
        indent = "~" * (len(line) - len(body))
        lines.append(f"\\BedrockCodeLine{{{indent}{_QUOTES.sub(_quote, body)}}}")
    return "\n".join(lines)


def _quote(match: re.Match[str]) -> str:
    return r"\textquotesingle{}" if match.group(0) == "'" else r"\textasciigrave{}"


def sail_reference(spec: IsaSpec, root: Path, directory: Path) -> SailReference:
    """Type-checks the model (its generated Sail goes into directory) and reads what the document shows from its
    documentation bundle. Raises LoadError when a body names a parameter that is not an operand of the instruction or
    when it calls a function without a helper entry.
    """
    model = bundle(spec, root, directory)
    data = model.data
    sources: dict[str, str] = {}
    operations: dict[str, Operation] = {}
    called: set[str] = set()
    for instruction in sail_instructions(spec, root):
        operation = _operations(instruction, data, root, sources)
        operations[instruction.path] = operation
        called.update(operation.calls)
    documented = {name: area for name, entry in data["vals"].items() if (area := _area(name, entry)) is not None}
    if missing := sorted(called - set(documented)):
        raise LoadError(f"Operation bodies call {', '.join(missing)}, which have no $[{ATTRIBUTE}] entry")
    return SailReference(operations, _helpers(spec, root, model, documented))


def _operations(instruction: Instruction, data: dict[str, Any], root: Path, sources: dict[str, str]) -> Operation:
    """The body of the instruction's function. When its forms call more than one function, each function in form order,
    as function NAME(parameters) = { body }, with a blank line between them.
    """
    names = instruction_functions(instruction)
    if names == [instruction.identity]:
        return _operation(instruction, instruction.identity, data, root, sources)[0]
    text, uses, calls = "", [], set()
    for name in names:
        operation, parameters = _operation(instruction, name, data, root, sources)
        if text:
            text += "\n\n"
        text += f"function {name}({', '.join(parameters)}) = {{\n"
        # Each body line gains an indentation of 2 characters, so a use on line k of the body moves 2(k + 1) further.
        for use in operation.uses:
            moved = len(text) + use.start + 2 * (operation.body.count("\n", 0, use.start) + 1)
            uses.append(HelperUse(use.name, moved, moved + use.end - use.start))
        text += "\n".join(f"  {line}" for line in operation.body.split("\n")) + "\n}"
        calls |= operation.calls
    return Operation(text, tuple(uses), frozenset(calls))


def _operation(
    instruction: Instruction, name: str, data: dict[str, Any], root: Path, sources: dict[str, str]
) -> tuple[Operation, list[str]]:
    """The body of the function name of the instruction's instruction.sail, and the names of its parameters."""
    found = data["functions"].get(name)
    if found is None:
        raise LoadError(f"{instruction.path}: its instruction.sail defines no function {name}")
    function = found["function"]
    own = beside(instruction, INSTRUCTION_FILE)
    if function["body"]["file"] != own:
        raise LoadError(f"{instruction.path}: function {name} is in {function['body']['file']}, not {own}")
    operands = {operand.name for form in instruction.forms for operand in form.operands()}
    parameters = _pattern_names(function["pattern"])
    for parameter in parameters:
        if parameter not in operands:
            raise LoadError(
                f"{instruction.path}: the Sail function names {parameter}, which is not an operand of the instruction"
            )
    body = function["body"]
    start = body["loc"][2]
    uses = []
    calls = set()
    for link in found.get("links", []):
        if link["type"] != "function":
            continue
        begin, end = link["loc"]
        text = _source(root, link["file"], sources)[begin:end]
        # Sail writes the field update F = x of [value with F = x] as a call of its own _update_<type>_<F>, at F.
        if link["id"].startswith("_update_") and link["id"].endswith(f"_{text}"):
            continue
        calls.add(link["id"])
        if text != link["id"]:
            raise LoadError(f"{instruction.path}: the bundle places {link['id']} at {link['file']} {begin}")
        if link["file"] == body["file"] and start <= begin < start + len(body["contents"]):
            uses.append(HelperUse(link["id"], begin - start, end - start))
    text, uses = _dedent(body["contents"], uses)
    return Operation(text, tuple(sorted(uses, key=lambda use: use.start)), frozenset(calls)), parameters


def _pattern_names(pattern: dict[str, Any]) -> list[str]:
    if pattern["type"] == "id":
        return [pattern["id"]]
    if pattern["type"] == "tuple":
        return [name for inner in pattern["patterns"] for name in _pattern_names(inner)]
    if pattern == {"type": "literal", "value": "()"}:
        return []
    raise LoadError(f"a Sail instruction function binds each operand to a name, not a {pattern['type']} pattern")


def _source(root: Path, file: str, sources: dict[str, str]) -> str:
    if file not in sources:
        sources[file] = (root / file).read_text()
    return sources[file]


def _dedent(body: str, uses: list[HelperUse]) -> tuple[str, list[HelperUse]]:
    """The body without blank first and last lines and without the indentation its lines share, with the uses moved
    to their places in that text.
    """
    lines = body.split("\n")
    offsets, position = [], 0
    for line in lines:
        offsets.append(position)
        position += len(line) + 1
    kept = [index for index, line in enumerate(lines) if line.strip()]
    first, last = kept[0], kept[-1]
    indent = min(len(lines[index]) - len(lines[index].lstrip(" ")) for index in kept)
    shown: list[str] = []
    starts: dict[int, int] = {}
    for index in range(first, last + 1):
        starts[index] = sum(len(line) + 1 for line in shown)
        shown.append(lines[index][indent:])

    def moved(offset: int) -> int:
        index = max(number for number, start in enumerate(offsets) if start <= offset)
        return starts[index] + offset - offsets[index] - indent

    return "\n".join(shown), [HelperUse(use.name, moved(use.start), moved(use.end)) for use in uses]


def _area(name: str, entry: dict[str, Any]) -> str | None:
    for attribute in entry["val"].get("attributes", []):
        if attribute[0] == ATTRIBUTE:
            if not isinstance(attribute[1], str):
                raise LoadError(f"$[{ATTRIBUTE}] of {name} names its area as a string")
            return attribute[1]
    return None


def _text(source: str | dict[str, Any]) -> str:
    return source if isinstance(source, str) else str(source["contents"])


def _helpers(spec: IsaSpec, root: Path, model: Bundle, documented: dict[str, str]) -> tuple[Helper, ...]:
    """Every helper in the order of its area's first helper, by the unit that declares it and then in model order;
    within an area, in the same order.
    """
    data = model.data
    order = {file: index for index, file in enumerate(model.files)}
    units = {unit.path: index for index, unit in enumerate(spec.units)}

    def place(name: str) -> tuple[int, int, int]:
        val = data["vals"][name]["val"]
        unit = units[_owner(spec, val).path]
        if isinstance(val["source"], str):
            return unit, len(order), 0
        return unit, order.get(val["source"]["file"], len(order)), val["source"]["loc"][2]

    types: dict[str, HelperEntry] = {}
    found: dict[str, list[Helper]] = {}
    for name in sorted(documented, key=place):
        val = data["vals"][name]["val"]
        named = dict.fromkeys(token for token in _IDENTIFIER.findall(_text(val["type"])) if token in data["types"])
        for token in named:
            if token not in types:
                types[token] = _type_entry(spec, root, token, data["types"][token]["type"], model.generated)
        found.setdefault(documented[name], []).append(
            Helper(
                documented[name],
                HelperEntry(name, _text(val["source"]), False, _prose(spec, root, val, name)),
                tuple(types[token] for token in named),
            )
        )
    return tuple(helper for helpers in found.values() for helper in helpers)


def _type_entry(
    spec: IsaSpec, root: Path, name: str, source: str | dict[str, Any], generated: frozenset[str]
) -> HelperEntry:
    """A helper type. A type of written Sail shows its definition. A type that the model generates from the
    declarations (in a file of generated) shows its head, and its prose names the declarations that give its members or
    its value, so that the entry does not repeat them. Raises LoadError when that prose does not exist.
    """
    if not isinstance(source, str) and source["file"] not in generated:
        return HelperEntry(name, _text(source), True, None)
    prose = f"{spec.base.root}/{PROSE.format(name=name)}"
    if not (root / prose).is_file():
        raise LoadError(f"the generated Sail type {name} needs its prose in {prose}")
    return HelperEntry(name, _text(source).split("\n", 1)[0].split(" = ", 1)[0], True, prose)


def _owner(spec: IsaSpec, val: dict[str, Any]) -> Unit:
    """The unit whose Sail declares a val: the unit with the longest root that holds its file; the base for
    generated Sail.
    """
    source = val["source"]
    file = PurePosixPath(source["file"]) if isinstance(source, dict) else None
    owner: Unit = spec.base
    for unit in spec.units:
        if file is not None and file.is_relative_to(unit.root) and len(unit.root) > len(owner.root):
            owner = unit
    return owner


def _prose(spec: IsaSpec, root: Path, val: dict[str, Any], name: str) -> str | None:
    """The prose of a helper, in the chapter directory of the unit whose Sail declares it, when it exists."""
    prose = f"{_owner(spec, val).root}/{PROSE.format(name=name)}"
    return prose if (root / prose).is_file() else None
