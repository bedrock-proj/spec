"""The lock that keeps two runs of the whole suite apart. The tests of each layer have their fixtures beside them
(D14): the ISA tests, with the temporary encodings of unlisted instructions (U-120), in isa/engine/tests/conftest.py,
and the ELF ABI tests in elf/engine/tests/conftest.py.
"""

from __future__ import annotations

import fcntl
import subprocess
import sys
from pathlib import Path
from typing import TextIO

import pytest

SPEC = Path(__file__).resolve().parents[2]


_SUITE_LOCK = pytest.StashKey[TextIO]()


def pytest_configure(config: pytest.Config) -> None:
    """A run of the whole suite (pytest without paths) waits until no other run of the whole suite in this repository
    or its worktrees is running.
    """
    if hasattr(config, "workerinput") or config.args_source is not pytest.Config.ArgsSource.TESTPATHS:
        return
    common = subprocess.run(
        ["git", "rev-parse", "--git-common-dir"], cwd=SPEC, capture_output=True, text=True, check=True
    ).stdout.strip()
    lock = (SPEC / common / "bedrock-spec-tests.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(
            f"Another run of the whole suite holds {lock.name}; waiting for it to finish.", file=sys.stderr, flush=True
        )
        fcntl.flock(lock, fcntl.LOCK_EX)
    config.stash[_SUITE_LOCK] = lock


def pytest_unconfigure(config: pytest.Config) -> None:
    lock = config.stash.get(_SUITE_LOCK, None)
    if lock is not None:
        lock.close()
