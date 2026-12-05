"""read_document: the one place that reads a declaration file."""

import pathlib

from ruamel.yaml import YAML

_YAML = YAML(typ="safe")


def read_document(file: pathlib.Path) -> object:
    """The YAML document in `file`."""
    return _YAML.load(file.read_text(encoding="utf-8"))
