import os
import pathlib
import subprocess
import sys

import pytest

from bedrock.declaration.path import Path
from bedrock.declaration.tree.node.declaration import DeclarationNode
from bedrock.declaration.tree.node.group import GroupNode
from bedrock.declaration.tree.root import NodeRoot
from bedrock.specification import Extensions, Isa

REPOSITORY = pathlib.Path(__file__).parents[3]


@pytest.mark.parametrize(
    ("path", "file"),
    [
        pytest.param("isa/extensions/FP/float_condition", "isa/extensions/FP/float_condition.yaml", id="FP"),
        pytest.param("isa/extensions/CFI/landing", "isa/extensions/CFI/landing.yaml", id="CFI"),
    ],
)
def test_extension_class_of_an_entry_module_reads_the_declarations_it_adds(path: str, file: str) -> None:
    root = NodeRoot()
    isa = Isa.load_into(REPOSITORY, None, None)
    assert isa is not None
    root.add_group(isa)
    declaration = root.find_node(Path.parse(path))
    assert isinstance(declaration, DeclarationNode)
    assert declaration.sources == [REPOSITORY / file]


def test_extension_engine_joins_the_import_path_when_its_entry_module_is_loaded() -> None:
    script = (
        "import pathlib\n"
        "from bedrock.declaration.path import Path\n"
        "from bedrock.declaration.tree.root import NodeRoot\n"
        "from bedrock.specification import Isa\n"
        "root = NodeRoot()\n"
        "root.add_group(Isa.load_into(pathlib.Path('.'), None, None))\n"
        "print(root.find_node(Path.parse('isa/extensions/FP/float_condition')).compute_path())\n"
    )
    environment = {"PATH": os.environ["PATH"], "PYTHONPATH": os.pathsep.join(["engine", "isa/engine"])}
    run = subprocess.run(
        [sys.executable, "-c", script], cwd=REPOSITORY, env=environment, capture_output=True, text=True, check=False
    )
    assert (run.returncode, run.stdout.strip()) == (0, "isa/extensions/FP/float_condition"), run.stderr


def test_entry_module_that_does_not_set_an_extension_class_is_rejected(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "path", [*sys.path])
    files = {
        "isa/extensions/extension.yaml": "- BROKENENTRY\n",
        "isa/extensions/BROKENENTRY/extension.yaml": "description: An extension whose entry module is wrong.\n",
        "isa/extensions/BROKENENTRY/engine/bedrock/brokenentry/__init__.py": "",
        "isa/extensions/BROKENENTRY/engine/bedrock/brokenentry/extension.py": "EXTENSION = object\n",
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    with pytest.raises(TypeError, match="must set EXTENSION"):
        Extensions.load_into(tmp_path / "isa", GroupNode("isa", None), None)
