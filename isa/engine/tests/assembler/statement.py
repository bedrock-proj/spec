"""Unit tests for the Lark `statement.lark` grammar and AST transformation (Assembler Source Grammar)."""

from __future__ import annotations

import pytest

from bedrock.assembler.statement import (
    AddressSyntax,
    Directive,
    ExpressionSyntax,
    FloatLiteral,
    IntToken,
    NameToken,
    NestedStatement,
    PunctToken,
    Statement,
    SymbolToken,
    read_line,
    read_statement,
    with_length,
)


def test_empty_comments_labels_and_directives() -> None:
    empty = read_line("")
    assert empty.labels == () and empty.body is None

    comment = read_line("   ; comment only")
    assert comment.labels == () and comment.body is None

    single_label = read_line("loop:")
    assert single_label.labels == (SymbolToken("loop", None, False, "loop"),)
    assert single_label.body is None

    multi_label = read_line("first: .Ltmp0: `a;b`: `c\\`d\\\\`:")
    assert [lbl.name for lbl in multi_label.labels] == ["first", ".Ltmp0", "a;b", "c`d\\"]
    assert multi_label.body is None

    directive = read_line("  .L0: .text foo, bar ; trailing")
    assert directive.labels == (SymbolToken(".L0", None, False, ".L0"),)
    assert directive.body == Directive(".text", "foo, bar")


def test_instruction_statement_parts_and_relocation_rules() -> None:
    stmt = read_statement("len 0x10, add.q 8, sp ; ignore me\r\n")
    assert stmt.requested == 16
    assert stmt.spelling == "ADD.Q"
    assert len(stmt.operands) == 2
    assert stmt.operands[0] == ExpressionSyntax((IntToken(8, "8"),))
    assert stmt.operands[1] == ExpressionSyntax((NameToken("sp"),))

    label_len = read_line("LEN: NOP")
    assert label_len.labels == (SymbolToken("LEN", None, False, "LEN"),)
    assert label_len.body == Statement(None, "NOP", ())

    quoted_reloc = read_statement("MOV.Q `R1`@abs64, `R1@abs64`")
    assert quoted_reloc.operands[0] == ExpressionSyntax((SymbolToken("R1", "abs64", True, "`R1`@abs64"),))
    assert quoted_reloc.operands[1] == ExpressionSyntax((SymbolToken("R1@abs64", None, True, "`R1@abs64`"),))

    ordered = read_statement("CMPXCHG.Q/SEQ_CST R1, R2, [R3]")
    assert ordered.spelling == "CMPXCHG.Q/SEQ_CST"
    assert isinstance(ordered.operands[2], AddressSyntax)

    assert with_length(8, "ADD.Q 8, SP") == "LEN 8, ADD.Q 8, SP"


def test_float_nested_and_address_operands() -> None:
    fp_dec = read_statement("FADD.S -0.1, F2")
    assert fp_dec.operands[0] == FloatLiteral("-0.1")

    fp_hex = read_statement("FADD.S 0x1.8p1, F2")
    assert fp_hex.operands[0] == FloatLiteral("0x1.8p1")

    fp_raw = read_statement("FADD.D !0x7FC00000, F1")
    assert fp_raw.operands[0] == FloatLiteral("!0x7FC00000")

    fp_typed = read_statement("FADD.D !S0x7FFFFFFF, F1")
    assert fp_typed.operands[0] == FloatLiteral("!S0x7FFFFFFF")

    addr = read_statement("ADD.L 5, [DS:R1 + R2 * 4 + -16]")
    assert isinstance(addr.operands[1], AddressSyntax)
    assert NameToken("DS") in addr.operands[1].tokens
    assert PunctToken("*") in addr.operands[1].tokens

    scale_group = read_statement("PMOV [DS:R1 + R2 * PREDICATE + 16], P3")
    assert isinstance(scale_group.operands[0], AddressSyntax)
    assert NameToken("PREDICATE") in scale_group.operands[0].tokens

    inc_dec = read_statement("ADD.L [R1++], [--R2]")
    assert isinstance(inc_dec.operands[0], AddressSyntax)
    assert PunctToken("++") in inc_dec.operands[0].tokens
    assert isinstance(inc_dec.operands[1], AddressSyntax)
    assert PunctToken("--") in inc_dec.operands[1].tokens

    nested = read_statement("REPNE R3, (CMP.B R4, [R1++])")
    assert isinstance(nested.operands[1], NestedStatement)
    assert nested.operands[1].statement.spelling == "CMP.B"


@pytest.mark.parametrize(
    "line",
    [
        "ADD. Q R1, R2",
        "ADD. R1, R2",
        "ADD.Q 010, R1",
        "FADD.D !S010, F1",
        "ADD.Q `bad\\x`, R1",
        "ADD.Q `unclosed, R1",
        "ADD.Q `R1`@, R1",
        "ADD.Q `R1` @abs64, R1",
        "loop:",
        ".text",
        "LEN 8, loop:",
        "ADD.Q 1, 2\nNOP",
    ],
)
def test_invalid_statements_rejected(line: str) -> None:
    with pytest.raises(ValueError):
        read_statement(line)
