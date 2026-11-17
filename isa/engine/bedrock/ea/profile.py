from __future__ import annotations

from typing import ClassVar

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.ea.form import EaForm
from bedrock.ea.update import ProfileUpdate
from bedrock.entity import Entity
from bedrock.event import Event
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope
from bedrock.ref import Ref


class EaProfile(Entity):
    """A unit's effective-address profile, declared in ea/ea.yaml; its forms are the member directories of ea/forms/.

    compact_bits is the width of the compact field that selects a form. Its forms share one compact encoding space.
    default_event is the event a compact or descriptor bit string that no form matches raises (U-167). update names
    the amounts of its autoupdate forms (manual 6, 6.1.2).
    """

    children: ClassVar = {"forms": DirectoryLayout("forms", "form", "form")}

    description: str
    compact_bits: int = Field(gt=0)
    default_event: Ref[Event]
    update: ProfileUpdate
    forms: Collection[Name[CollectionScope], EaForm] = Field(default_factory=lambda: Collection((), ()))
