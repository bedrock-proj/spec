"""The specification tree: the root node of each specification, and the resolution of references among its nodes."""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import overload

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.node.error import SpecificationTreeError
from bedrock.node.failure import NodeFailure
from bedrock.node.file import NodeFile
from bedrock.node.main import Node
from bedrock.node.reference import NodeReference
from bedrock.node.reference_error import SpecificationReferenceError


@dataclass(slots=True)
class SpecificationTree:
    """The root node of each specification, by the name a reference starts with (`isa`, `elf`, `c/abi`).

    `scopes` maps each extension's directory to the extensions seen from it: itself and the extensions it depends on,
    directly or not. The base module sees no extension. `resolved` holds the identity of every reference resolved so
    far.
    """

    roots: Mapping[str, Node]
    scopes: Mapping[Path, frozenset[Path]] = field(default_factory=dict[Path, frozenset[Path]])
    resolved: set[int] = field(default_factory=set[int])

    def add_root(self, spec: str, root: Node) -> None:
        """Make `root` the root of `spec`."""
        self.roots = {**self.roots, spec: root}

    def freeze(self, spec: str) -> None:
        """Stop every change to the nodes under `spec`, once it is joined."""
        for node in self.walk(spec):
            node.freeze()

    def find_root[NodeT: Node](self, spec: str, kind: type[NodeT]) -> NodeT:
        """The root of `spec`, which is a `kind`."""
        root = self.roots[spec]
        if not isinstance(root, kind):
            raise TypeError(f"the root of {spec} is not of the kind asked for")
        return root

    def find_scope(self, module: Path | None) -> frozenset[Path]:
        """The extensions seen from `module`, the directory of an extension or `None` for the base module."""
        return frozenset() if module is None else self.scopes.get(module, frozenset({module}))

    def walk(self, spec: str) -> Iterator[Node]:
        """Every node under the root of `spec`, each before its children."""
        pending = [self.roots[spec]]
        while pending:
            node = pending.pop()
            yield node
            pending.extend(reversed(list(node.children.values())))

    def look_up(self, reference: SpecificationReferenceDeclaration, scope: frozenset[Path] | None = None) -> Node:
        """The node `reference`'s path names, seen from `scope` (every node when `None`), without its members.

        Raise `SpecificationReferenceError` when there is none.
        """
        node = self.roots.get(reference.spec)
        if node is None:
            raise SpecificationReferenceError("reference_unresolved", f"no {reference.spec} in the tree")
        walked: str = reference.spec
        for part in reference.path:
            child = node.find_child(part)
            if child is None:
                raise SpecificationReferenceError("reference_unresolved", f"no {part} in {walked}")
            walked = f"{walked}/{part}"
            if not child.is_seen_from(scope):
                raise SpecificationReferenceError(
                    "reference_scope", f"{walked} belongs to an extension this module does not depend on"
                )
            node = child
        return node

    def resolve_node_reference(
        self, expected: NodeReference, scope: frozenset[Path] | None = None
    ) -> Node | Declaration:
        """The node or record `expected.reference` names, seen from `scope`, which is of a kind its place takes.
        Mark the reference resolved.

        Raise `SpecificationReferenceError` when there is none, or when it is of no kind the place takes.
        """
        reference = expected.reference
        node = self.look_up(reference, scope)
        target: Node | Declaration
        if reference.members:
            if not expected.members:
                raise SpecificationReferenceError("reference_member", "this place takes a reference without members")
            member = node.find_member(reference.members, self)
            if member is None:
                raise SpecificationReferenceError("reference_unresolved", f"no member {'.'.join(reference.members)}")
            if not isinstance(member, expected.members):
                raise SpecificationReferenceError("reference_kind", "the member is of no kind this place takes")
            target = member
        else:
            if not expected.nodes:
                raise SpecificationReferenceError("reference_member", "this place takes a reference to a member")
            if not isinstance(node, expected.nodes):
                raise SpecificationReferenceError("reference_kind", "the node is of no kind this place takes")
            target = node
        self.resolved.add(id(reference))
        return target

    @overload
    def resolve[NodeT: Node](self, reference: SpecificationReferenceDeclaration, kind: type[NodeT]) -> NodeT: ...

    @overload
    def resolve[FirstT: Node, SecondT: Node](
        self, reference: SpecificationReferenceDeclaration, kind: tuple[type[FirstT], type[SecondT]]
    ) -> FirstT | SecondT: ...

    @overload
    def resolve[FirstT: Node, SecondT: Node, ThirdT: Node](
        self, reference: SpecificationReferenceDeclaration, kind: tuple[type[FirstT], type[SecondT], type[ThirdT]]
    ) -> FirstT | SecondT | ThirdT: ...

    def resolve(self, reference: SpecificationReferenceDeclaration, kind: type[Node] | tuple[type[Node], ...]) -> Node:
        """The node `reference` names, of the kind `kind` or of one of the kinds it lists. Mark the reference
        resolved. Raise `SpecificationReferenceError` when there is none."""
        kinds = kind if isinstance(kind, tuple) else (kind,)
        node = self.resolve_node_reference(NodeReference(reference, nodes=kinds))
        if not isinstance(node, Node):
            raise SpecificationReferenceError("reference_kind", "the reference names a member, not a node")
        return node

    def resolve_member[DeclarationT: Declaration](
        self, reference: SpecificationReferenceDeclaration, kind: type[DeclarationT]
    ) -> DeclarationT:
        """The record `reference`'s members name, of the kind `kind`. Mark the reference resolved. Raise
        `SpecificationReferenceError` when there is none."""
        member = self.resolve_node_reference(NodeReference(reference, members=(kind,)))
        if not isinstance(member, kind):
            raise SpecificationReferenceError("reference_kind", "the reference names a node, not a member")
        return member

    def check_references(self, spec: str) -> None:
        """Resolve the references of every node under `spec`, each with the kinds its place takes, seen from the module
        of its file. Every reference in a file a node holds must be resolved: one that no node states, and that was not
        resolved before, fails too.

        Raise `SpecificationTreeError` with the failures of every file.
        """
        self._check_references(spec, lambda file: self.find_scope(file.module))

    def check_references_from_everywhere(self, spec: str) -> None:
        """Resolve the references of every node under `spec` as `check_references` does, each seen from everywhere, as
        the files of an ABI are."""
        self._check_references(spec, lambda file: None)

    def _check_references(self, spec: str, scope_of: Callable[[NodeFile], frozenset[Path] | None]) -> None:
        # The references of every node under `spec`, each seen from the scope `scope_of` gives its file.
        nodes = list(self.walk(spec))
        owners: dict[int, tuple[NodeFile, SpecificationReferenceDeclaration]] = {}
        for node in nodes:
            for file in node.files:
                for reference in file.declaration.references:
                    owners[id(reference)] = (file, reference)
        failures: list[NodeFailure] = []
        stated: set[int] = set()
        for node in nodes:
            for expected in node.references:
                owner = owners.get(id(expected.reference))
                if owner is None:
                    raise ValueError(f"{node.directory}: a node states a reference that no file it holds has")
                file = owner[0]
                stated.add(id(expected.reference))
                try:
                    self.resolve_node_reference(expected, scope_of(file))
                except SpecificationReferenceError as error:
                    failures.append(NodeFailure(file.path, error.kind, str(error), expected.reference.text))
        for identity, (file, reference) in owners.items():
            if identity not in stated and identity not in self.resolved:
                failures.append(
                    NodeFailure(file.path, "reference_unchecked", "no node resolves this reference", reference.text)
                )
        failed = SpecificationTreeError.of(f"references under {spec} fail", failures)
        if failed is not None:
            raise failed

    def check_nodes(self, spec: str) -> None:
        """Run the checks of every node under `spec` that look into other files. Raise `SpecificationTreeError` with the
        failures of every file."""
        failures = [failure for node in self.walk(spec) for failure in node.check(self)]
        failed = SpecificationTreeError.of(f"checks under {spec} fail", failures)
        if failed is not None:
            raise failed
