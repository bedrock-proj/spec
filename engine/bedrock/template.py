"""The pieces that a consumer keeps at the relative path of a model module: Jinja2 templates and their macros
(D8, D16), and the consumer's concept modules (D9, Q11)."""

from __future__ import annotations

import importlib
import importlib.util
import inspect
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

    def _find_macros(
        self,
        target: object,
        macro_name: str,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> tuple[type[Any], list[Path], list[tuple[Path, Callable[..., Any]]]]:
        if isinstance(target, type):
            target_type: type[Any] = target
        else:
            element_type = getattr(target, "element_type", None)
            target_type = element_type if isinstance(element_type, type) else type(target)

        candidates = self._candidate_paths(target_type)
        search_dirs = [str(directory) for directory in dict.fromkeys(r for _, r in self.roots)]
        matches: list[tuple[Path, Callable[..., Any]]] = []
        for root_dir, template_path in candidates:
            rel_template = template_path.relative_to(root_dir).as_posix()
            ordered_dirs = list(dict.fromkeys([str(root_dir), *search_dirs]))
            env = self.environment.overlay(loader=FileSystemLoader(ordered_dirs))
            template = env.get_template(rel_template)
            module = template.make_module(dict(context)) if context is not None else template.module
            attr = getattr(module, macro_name, None)
            if isinstance(attr, Macro):
                matches.append((template_path, attr))
        return target_type, [path for _, path in candidates], matches

    def resolve(
        self,
        target: object,
        macro_name: str,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> Callable[..., Any]:
        """Find the unique macro named `macro_name` for `target`'s type MRO across registered template roots."""
        target_type, candidate_paths, matches = self._find_macros(target, macro_name, context=context)
        if not matches:
            searched = ", ".join(str(path) for path in candidate_paths) or "<none>"
            raise TemplateError(f"no macro {macro_name!r} for {target_type.__qualname__} (searched: {searched})")
        if len(matches) > 1:
            conflicts = ", ".join(str(path) for path, _ in matches)
            raise TemplateError(
                f"ambiguous macro {macro_name!r} for {target_type.__qualname__}: defined in {conflicts}"
            )
        return matches[0][1]

    def resolve_all(
        self,
        target: object,
        macro_name: str,
        *,
        context: Mapping[str, Any] | None = None,
    ) -> tuple[Callable[..., Any], ...]:
        """Find all macros named `macro_name` along `target`'s MRO across registered template roots."""
        _, _, matches = self._find_macros(target, macro_name, context=context)
        return tuple(macro for _, macro in matches)


def consumer_module(model: str, consumer: str) -> str | None:
    """The module of `consumer` at the relative path of the model module `model`, if there is one: under
    `bedrock.<package>.<consumer>` when the package of `model` has that consumer (an extension's), else under
    `bedrock.<consumer>`.
    """
    root, _, rest = model.partition(".")
    if root != "bedrock" or not rest:
        return None
    package, _, tail = rest.partition(".")
    if importlib.util.find_spec(f"{root}.{package}") and importlib.util.find_spec(f"{root}.{package}.{consumer}"):
        candidate = f"{root}.{package}.{consumer}.{tail}"
    else:
        candidate = f"{root}.{consumer}.{rest}"
    try:
        found = importlib.util.find_spec(candidate)
    except ModuleNotFoundError:
        return None
    return candidate if found is not None else None


def consumer_class(
    model: type[Any], consumer: str, contract: type[Any], takes: Callable[[type[Any]], type[Any]]
) -> type[Any] | None:
    """The concrete subclass of `contract` that the module of `consumer` at the relative path of `model`, or of the
    nearest type it extends, defines for that type; `takes` gives the model type that a subclass takes.
    """
    for cls in model.__mro__:
        module = consumer_module(cls.__module__, consumer)
        if module is None:
            continue
        found = [
            member
            for _, member in inspect.getmembers(importlib.import_module(module), inspect.isclass)
            if issubclass(member, contract) and not inspect.isabstract(member) and takes(member) is cls
        ]
        if found:
            (taken,) = found
            return taken
    return None
