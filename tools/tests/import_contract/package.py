from bedrock.import_contract.package import extension_packages


def test_extensions_with_an_engine_and_their_packages() -> None:
    assert extension_packages() == {
        "CFI": "bedrock.cfi",
        "FP": "bedrock.fp",
        "FPTRANSA": "bedrock.fptransa",
        "VECTOR": "bedrock.vector",
        "VECTORFP": "bedrock.vectorfp",
    }
