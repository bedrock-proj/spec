"""The lines of assembler source that more than one shortest encoding takes (Assembly Length section), with and
without a length request.

The length of an encoding is the base of its template and the bytes of the way of each group of operands, and the
lines it takes are the product of what each way takes. So when one template writes a full shape alone, or a group is
the same in every template that writes it, the shortest ways of that group decide the ties there on their own. The
other groups of templates that share a full shape are compared as whole encodings.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import product

from bedrock.statement.encodings import Encoding, Template, Way
from bedrock.statement.line import Hole, Part, meet, uncovered
from bedrock.statement.parse import with_length
from bedrock.statement.value import Integers, Values

# The shape of each operand of a line.
Shape = tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Tie:
    """A line, its shortest required length and the encodings of that length that take it. requested says that the
    line has a length request: only extended forms encode it.
    """

    line: str
    length: int
    encodings: tuple[Encoding, ...]
    requested: bool

    def describe(self) -> str:
        line = with_length(self.length, self.line) if self.requested else self.line
        return "\n".join([f"{line}  ({self.length} bytes)", *(f"  {found.describe()}" for found in self.encodings)])


def ties(found: Sequence[Template], widths: frozenset[int] | None = None) -> list[Tie]:
    """Every tie: first for lines without a length request, then for lines with one. widths are the payload widths
    that take a symbol, which a relocation writes; None takes a symbol in a payload of every width.
    """
    if widths is not None:
        found = [_symbols(template, widths) for template in found]
    return _ties(found, False) + _ties([template for template in found if template.extended], True)


def _symbols(template: Template, widths: frozenset[int]) -> Template:
    """The template with each place taking a symbol only in a payload whose width widths holds."""

    def part(found: Part) -> Part:
        if isinstance(found, Hole) and isinstance(found.values, Integers):
            return found.taking(found.values.symbols(widths))
        return found

    groups = tuple(
        tuple(Way(tuple(part(item) for item in way.parts), way.eas) for way in group) for group in template.groups
    )
    return replace(template, groups=groups)


def _ties(found: Sequence[Template], requested: bool) -> list[Tie]:
    by_spelling: dict[str, list[Template]] = defaultdict(list)
    for template in found:
        for spelling in template.spellings:
            by_spelling[spelling].append(template)
    reported: dict[object, Tie] = {}
    for spelling in sorted(by_spelling):
        members = by_spelling[spelling]
        shared = _shared(members)
        for full, sharing in shared.items():
            for key, tie in _joint(spelling, full, sharing, requested):
                reported.setdefault(key, tie)
        for template in members:
            for key, tie in _alone(spelling, template, shared, requested):
                reported.setdefault(key, tie)
    return list(reported.values())


def _shared(members: Sequence[Template]) -> dict[Shape, list[Template]]:
    """Each full shape that two or more of the templates write, with the templates that write it."""
    shared: dict[Shape, list[Template]] = defaultdict(list)
    shapes = [[{way.positions for way in group} for group in template.groups] for template in members]
    by_position = [
        [{found[offset] for found in group} for group in item for offset in range(_width(group))] for item in shapes
    ]
    for first in range(len(members)):
        for second in range(first + 1, len(members)):
            if members[first].positions != members[second].positions:
                continue
            common = [left & right for left, right in zip(by_position[first], by_position[second], strict=True)]
            if not all(common):
                continue
            for full in product(*common):
                if _writes(shapes[first], full) and _writes(shapes[second], full):
                    for index in (first, second):
                        if members[index] not in shared[full]:
                            shared[full].append(members[index])
    return shared


def _width(group: set[tuple[tuple[str, ...], ...]] | Sequence[Way]) -> int:
    """The number of operands in a group."""
    item = next(iter(group))
    return len(item.positions if isinstance(item, Way) else item)


def _writes(shapes: list[set[tuple[tuple[str, ...], ...]]], full: Shape) -> bool:
    """Some way of each group writes its operands in the shapes of full."""
    start = 0
    for group in shapes:
        width = _width(group)
        if full[start : start + width] not in group:
            return False
        start += width
    return True


def _slices(template: Template, full: Shape) -> list[list[Way]]:
    """For each group of the template, its ways that write their operands in the shapes of full."""
    start, found = 0, []
    for group in template.groups:
        width = _width(group)
        found.append([way for way in group if way.positions == full[start : start + width]])
        start += width
    return found


def _same(ways: Sequence[Way]) -> tuple[object, ...]:
    return tuple((way.positions, way.values, way.bytes) for way in ways)


def _joint(spelling: str, full: Shape, sharing: Sequence[Template], requested: bool) -> Iterator[tuple[object, Tie]]:
    """The ties on lines of a full shape that two or more templates write. A group whose ways are the same in each of
    the templates is decided on its own; the encodings are compared over the other groups.
    """
    slices = [_slices(template, full) for template in sharing]
    spans = [_spans(template) for template in sharing]
    common: dict[tuple[int, int], Sequence[Way]] = {}
    for span, ways in zip(spans[0], slices[0], strict=True):
        found_in = [
            item[spans[index].index(span)] if span in spans[index] else None for index, item in enumerate(slices)
        ]
        if all(other is not None and _same(other) == _same(ways) for other in found_in):
            common[span] = ways
    fill = {span: min(ways, key=lambda way: way.bytes) for span, ways in common.items()}
    found = sorted(
        (
            Encoding(template, ways)
            for template, item, own in zip(sharing, slices, spans, strict=True)
            for ways in product(
                *([fill[span]] if span in fill else group for span, group in zip(own, item, strict=True))
            )
        ),
        key=lambda encoding: encoding.length,
    )
    covers: dict[tuple[int, frozenset[str]], list[tuple[Values, ...]]] = {}
    for first, left in enumerate(found):
        for right in found[first + 1 :]:
            if right.length != left.length:
                break
            piece = meet(left.values, right.values)
            if piece is None:
                continue
            allowed = left.template.required | right.template.required
            shorter = covers.setdefault(
                (left.length, allowed),
                [item.values for item in found if item.length < left.length and item.template.required <= allowed],
            )
            rest = uncovered(piece, shorter)
            if rest is None:
                continue
            point = tuple(values.single() for values in rest)
            tied = tuple(
                item
                for item in found
                if item.length == left.length
                and item.template.required <= allowed
                and meet(item.values, point) is not None
            )
            key = (requested, frozenset((id(item.template), *map(id, item.ways)) for item in tied))
            yield key, Tie(left.box().line(spelling, point), left.length, tied, requested)
    if found:
        shortest = found[0]
        own = _spans(shortest.template)
        for span, ways in common.items():
            index = own.index(span)
            yield from _group_ties(spelling, shortest.template, index, ways, shortest.ways, requested)


def _spans(template: Template) -> list[tuple[int, int]]:
    """The first position and the number of positions of each group of the template."""
    spans, start = [], 0
    for group in template.groups:
        spans.append((start, _width(group)))
        start += _width(group)
    return spans


def _alone(
    spelling: str, template: Template, shared: dict[Shape, list[Template]], requested: bool
) -> Iterator[tuple[object, Tie]]:
    """The ties on lines whose full shape no other template writes, which the shortest ways of one group decide. The
    other groups take a way each such that no other template writes the full shape.
    """
    for index, group in enumerate(template.groups):
        by_shape: dict[tuple[str, ...], list[Way]] = defaultdict(list)
        for way in group:
            by_shape[way.shape].append(way)
        for ways in by_shape.values():
            others = _completion(template, index, ways[0], shared)
            if others is not None:
                yield from _group_ties(
                    spelling, template, index, ways, (*others[:index], ways[0], *others[index:]), requested
                )


def _group_ties(
    spelling: str, template: Template, index: int, ways: Sequence[Way], filled: Sequence[Way], requested: bool
) -> Iterator[tuple[object, Tie]]:
    """The lines on which two or more of the ways of group index, all of one shape, are shortest, with filled giving
    the way of each other group.
    """
    ordered = sorted(ways, key=lambda way: way.bytes)
    for first, left in enumerate(ordered):
        for right in ordered[first + 1 :]:
            if right.bytes != left.bytes:
                break
            piece = meet(left.values, right.values)
            if piece is None:
                continue
            rest = uncovered(piece, [way.values for way in ordered if way.bytes < left.bytes])
            if rest is None:
                continue
            point = tuple(values.single() for values in rest)
            tied = [way for way in ordered if way.bytes == left.bytes and meet(way.values, point) is not None]
            encodings = tuple(Encoding(template, (*filled[:index], way, *filled[index + 1 :])) for way in tied)
            values = [value for way in encodings[0].ways for value in way.values]
            offset = sum(len(way.values) for way in filled[:index])
            values[offset : offset + len(point)] = point
            key = (requested, id(template), index, frozenset(map(id, tied)))
            yield key, Tie(encodings[0].box().line(spelling, values), encodings[0].length, encodings, requested)


def _completion(
    template: Template, index: int, way: Way, shared: dict[Shape, list[Template]]
) -> tuple[Way, ...] | None:
    """A way for each other group such that no other template writes the full shape, or None when there is none."""
    choices = []
    for position, group in enumerate(template.groups):
        if position != index:
            shortest: dict[tuple[tuple[str, ...], ...], Way] = {}
            for other in sorted(group, key=lambda found: -found.bytes):
                shortest[other.positions] = other
            choices.append(list(shortest.values()))
    for others in product(*choices):
        ordered = (*others[:index], way, *others[index:])
        if tuple(shape for item in ordered for shape in item.positions) not in shared:
            return tuple(others)
    return None
