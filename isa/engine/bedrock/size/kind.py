from __future__ import annotations

from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.size.table import SizeTable
from bedrock.unit import Unit


class SizeKind(DeclarationKind[Unit, SizeTable]):
    def check(self, context: LoadContext, unit: Unit, table: SizeTable) -> None:
        for size_set in table.sets:
            size_set.check()


SIZE = SizeKind("size", "size.yaml", SizeTable)
