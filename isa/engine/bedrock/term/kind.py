from __future__ import annotations

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.loader.kind import CollectionKind
from bedrock.term import Term
from bedrock.unit import Unit

TERMS = CollectionKind[Unit, Term](
    "terms", DirectoryLayout("terms", "term", "term"), Collection[Name[CollectionScope], Term]
)
