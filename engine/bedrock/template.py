"""MRO-based Jinja2 template and fragment macro resolution (D8, D16)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader
from jinja2.runtime import Macro


class TemplateError(Exception):
    """Raised when a fragment macro cannot be found or matches more than one template."""


class TemplateResolver:
    """Resolve fragment macros by walking the target type's MRO over `(package_prefix, template_root)` pairs."""

    def __init__(
        self,
        environment: Environment,
        roots: Sequence[tuple[str, Path]],
        *,
        extension: str = ".tex.j2",
    ) -> None:
        self.environment = environment
        self.roots = tuple(roots)
        self.extension = extension

    def _candidate_paths(self, target_type: type[Any]) -> list[tuple[Path, Path]]:
        candidates: list[tuple[Path, Path]] = []
        seen: set[Path] = set()
        for cls in target_type.__mro__:
            if cls is object:
                continue
            mod = cls.__module__
            for prefix, root_dir in self.roots:
                if mod == prefix:
                    rel_parts: tuple[str, ...] = ()
                elif mod.startswith(f"{prefix}."):
                    rel_parts = tuple(mod.removeprefix(f"{prefix}.").split("."))
                else:
                    continue

                probes: list[Path] = []
                if rel_parts:
                    probes.append(root_dir.joinpath(*rel_parts[:-1], f"{rel_parts[-1]}{self.extension}"))
                    probes.append(root_dir.joinpath(*rel_parts, f"__init__{self.extension}"))
                else:
                    probes.append(root_dir / f"__init__{self.extension}")

                for path in probes:
                    if path not in seen and path.is_file():
                        seen.add(path)
                        candidates.append((root_dir, path))
        return candidates

    def resolve(
        self,
        target: object,
        macro_name: str,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> Callable[..., Any]:
        """Find the unique macro named `macro_name` for `target`'s type MRO across registered template roots."""
        if isinstance(target, type):
            target_type: type[Any] = target
        else:
            element_type = getattr(target, "element_type", None)
            target_type = element_type if isinstance(element_type, type) else type(target)

        candidates = self._candidate_paths(target_type)
        matches: list[tuple[Path, Callable[..., Any]]] = []
        for root_dir, template_path in candidates:
            rel_template = template_path.relative_to(root_dir).as_posix()
            env = self.environment.overlay(loader=FileSystemLoader(root_dir))
            template = env.get_template(rel_template)
            module = template.make_module(dict(context)) if context is not None else template.module
            attr = getattr(module, macro_name, None)
            if isinstance(attr, Macro):
                matches.append((template_path, attr))

        if not matches:
            searched = ", ".join(str(path) for _, path in candidates) or "<none>"
            raise TemplateError(
                f"no macro {macro_name!r} for {target_type.__qualname__} (searched: {searched})"
            )
        if len(matches) > 1:
            conflicts = ", ".join(str(path) for path, _ in matches)
            raise TemplateError(
                f"ambiguous macro {macro_name!r} for {target_type.__qualname__}: defined in {conflicts}"
            )
        return matches[0][1]
