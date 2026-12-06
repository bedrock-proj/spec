"""read_document: the one place that reads a declaration file."""

import io
import pathlib

from ruamel.yaml import YAML

_YAML = YAML(typ="safe")


class _NamedText(io.StringIO):
    """The text of a file under the file's name, which the YAML reader puts in its errors."""

    def __init__(self, text: str, name: str) -> None:
        super().__init__(text)
        self.name = name


def read_document(file: pathlib.Path) -> object:
    """The YAML document in `file`. A syntax error names `file`."""
    return _YAML.load(_NamedText(file.read_text(encoding="utf-8"), str(file)))
