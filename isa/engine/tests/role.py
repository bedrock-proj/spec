"""Unit tests for closed declaration `Role` enum."""

from __future__ import annotations

from bedrock.role import Role


def test_role_enum_contains_all_d6_roles() -> None:
    assert {r.value for r in Role} == {
        "program_counter",
        "stack_pointer",
        "code_segment",
        "stack_segment",
        "data_segment",
        "flags",
        "fflags",
        "absolute",
    }
