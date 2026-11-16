from __future__ import annotations

from bedrock.key.scope import KeyScope


class SharedScope(KeyScope):
    """A scope every collection that names it shares. A parametrized one is split by an owner (OpcodePattern[space])."""
