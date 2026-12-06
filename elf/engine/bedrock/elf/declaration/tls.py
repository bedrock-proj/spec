"""`tls.yaml`: the thread-local storage access models."""

from collections.abc import Sequence

from bedrock.declaration.list_collection import ListCollection
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class TlsModelDeclaration(Declaration):
    """A TLS access model and the relocations its code uses."""

    name: str
    relocations: Sequence[SpecificationReferenceDeclaration]


class TlsDeclaration(Declaration):
    """The TLS access models."""

    models: ListCollection[TlsModelDeclaration]
