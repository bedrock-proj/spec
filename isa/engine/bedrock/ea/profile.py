from __future__ import annotations

from typing import Any, ClassVar

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.emits_keys import EmitsKeysMixin, EmittedKey
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.ea.form import EaForm
from bedrock.ea.update import ProfileUpdate
from bedrock.entity import Entity
from bedrock.event import Event
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.ref import Ref


class EaProfile(Entity, EmitsKeysMixin):
    """A unit's effective-address profile, declared in ea/ea.yaml; its own forms are the member directories of
    ea/forms/, and shared names forms of another profile that it uses as they are (manual 6: an extension profile
    reuses the address calculation and the extended descriptors). A form computes an address; the instruction that
    uses the operand interprets the value, so one form serves profiles whose values differ.

    compact_bits is the width of the compact field that selects a form. Its forms share one compact encoding space.
    default_event is the event a compact or descriptor bit string that no form matches raises (U-167). update names
    the amounts of its autoupdate forms (manual 6, 6.1.2).
    """

    children: ClassVar = {"forms": DirectoryLayout("forms", "form", "form", required=False)}

    description: str
    compact_bits: int = Field(gt=0)
    default_event: Ref[Event]
    update: ProfileUpdate
    forms: Collection[Name[CollectionScope], EaForm] = Field(default_factory=lambda: Collection((), ()))
    shared: list[Ref[EaForm]] = []

    @property
    def all_forms(self) -> list[EaForm]:
        """Its own forms, then the shared ones."""
        return [*self.forms, *(form.get() for form in self.shared)]

    def emitted_keys(self, context: Any, parent: Any, where: str) -> list[EmittedKey]:
        """The compact and descriptor keys of the shared forms, in this profile's encoding spaces."""
        return [key for form in self.shared for key in form.get().emitted_keys(context, self, where)]
