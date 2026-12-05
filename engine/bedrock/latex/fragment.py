"""Expansion of `\\BedrockRef` and `\\BedrockFragment` calls in chapter and entity prose (D2, D8)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from collections.abc import Set as AbstractSet
from typing import Any

from markupsafe import Markup

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.declaration.specification import Spec
from bedrock.latex.reference import REF_RE, format_reference, resolve_reference
from bedrock.template import TemplateError, TemplateResolver

FRAGMENT_RE = re.compile(r"\\BedrockFragment\{([^{}]*)\}\{([^{}]*)\}")


class FragmentExpander:
    """Resolve `\\BedrockRef` and `\\BedrockFragment` inside specification prose."""

    def __init__(
        self,
        spec: Spec,
        resolver: TemplateResolver,
        *,
        anchored: AbstractSet[Path] | None = None,
        extra_targets: Mapping[Path, object] | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> None:
        self.spec = spec
        self.resolver = resolver
        self.anchored: AbstractSet[Path] = frozenset(spec.entities) if anchored is None else anchored
        self.extra_targets: Mapping[Path, object] = {} if extra_targets is None else dict(extra_targets)
        self.context: Mapping[str, Any] | None = dict(context) if context is not None else None
        self._prose_owners: dict[str, Entity] = {}
        for entity in spec.entities.values():
            for prose_ref in entity.prose_files:
                self._prose_owners[prose_ref.file.as_posix()] = entity
                if prose_ref.file.is_relative_to(spec.root):
                    self._prose_owners[prose_ref.file.relative_to(spec.root).as_posix()] = entity

    def lookup(self, raw_path: str, where: str) -> object:
        """Resolve `raw_path` to an extra target, root spec, entity, or collection."""
        try:
            parsed = Path.parse(raw_path)
        except LoadError as error:
            raise LoadError(f"{where}: {error.message}", path=raw_path) from None

        if parsed in self.extra_targets:
            return self.extra_targets[parsed]
        if parsed == self.spec.root_path:
            return self.spec
        if parsed in self.spec.entities:
            return self.spec.entities[parsed]
        if parsed in self.spec.collections:
            return self.spec.collections[parsed]
        raise LoadError(
            f"{where}: \\BedrockFragment names {raw_path}, which no declaration or collection has",
            path=raw_path,
        )

    def render_reference(self, raw_path: str, shown: str | None, where: str) -> Markup:
        """Expand a single `\\BedrockRef` invocation."""
        resolved = resolve_reference(
            raw_path,
            self.spec.entities,
            anchored=self.anchored,
            prose_owner=self._prose_owners.get(where),
            shown=shown,
            where=where,
        )
        return format_reference(resolved)

    def render_fragment(self, raw_path: str, name: str, where: str) -> Markup:
        """Expand a single `\\BedrockFragment` invocation using `TemplateResolver`."""
        target = self.lookup(raw_path, where)
        try:
            macro = self.resolver.resolve(target, name, context=self.context)
        except TemplateError as error:
            raise LoadError(f"{where}: {raw_path}: {error}", path=raw_path) from None
        return Markup(str(macro(target)))

    def expand(self, text: str, where: str) -> Markup:
        """Replace all `\\BedrockRef` and `\\BedrockFragment` markers in `text`."""
        with_refs = REF_RE.sub(
            lambda match: str(self.render_reference(match.group(2), match.group(1), where)),
            text,
        )
        with_fragments = FRAGMENT_RE.sub(
            lambda match: str(self.render_fragment(match.group(1), match.group(2), where)),
            with_refs,
        )
        return Markup(with_fragments)

    def render_prose(self, entity: Entity) -> tuple[Markup, ...]:
        """Read and expand every prose file attached to `entity`."""
        rendered: list[Markup] = []
        for prose_ref in entity.prose_files:
            content = prose_ref.file.read_text(encoding="utf-8")
            where = (
                prose_ref.file.relative_to(self.spec.root).as_posix()
                if prose_ref.file.is_relative_to(self.spec.root)
                else prose_ref.file.as_posix()
            )
            rendered.append(self.expand(content, where))
        return tuple(rendered)
