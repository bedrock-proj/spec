import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.reference_text import SpecificationReferenceText
from bedrock.elf.declaration.plt import PltDeclaration
from tests.specification import ELF

_JUMP = "JMP.Q [PC + function@gotpcrel64]"
_SELECTOR = SpecificationReferenceText(
    "elf/properties#GNU_PROPERTY_BEDROCK_FEATURE_1_AND.GNU_PROPERTY_BEDROCK_FEATURE_1_CFI"
)


def test_plt_reads() -> None:
    plt = load(PltDeclaration, ELF / "plt.yaml")
    assert (plt.bytes, plt.align, plt.padding) == (32, 16, "NOP")
    assert plt.forms[0].selector is None
    selector = plt.forms[1].selector
    assert selector is not None and selector.members == (
        "GNU_PROPERTY_BEDROCK_FEATURE_1_AND",
        "GNU_PROPERTY_BEDROCK_FEATURE_1_CFI",
    )
    assert plt.forms[1].instructions == ["CFILAND", _JUMP]


@pytest.mark.parametrize("selectors", [[None, None], [_SELECTOR], []], ids=["two defaults", "no default", "no form"])
def test_rejects_forms_without_exactly_one_default(selectors: list[str | None]) -> None:
    forms = [
        {"name": f"form{index}", "instructions": [_JUMP]} | ({} if selector is None else {"selector": selector})
        for index, selector in enumerate(selectors)
    ]
    with pytest.raises(ValidationError, match="exactly one form"):
        PltDeclaration.model_validate({"bytes": 32, "align": 16, "forms": forms, "padding": "NOP"})
