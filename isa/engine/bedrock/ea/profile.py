from __future__ import annotations

from pydantic import PrivateAttr

from bedrock.ea.form import EaForm
from bedrock.entity import Entity


class EaProfile(Entity):
    """A unit's effective-address profile, declared in ea/ea.yaml; its forms are the collection ea/forms/.

    Its forms share one compact encoding space and one name space.
    """

    description: str

    _forms: list[EaForm] = PrivateAttr(default_factory=list)

    @property
    def forms(self) -> tuple[EaForm, ...]:
        return tuple(self._forms)
