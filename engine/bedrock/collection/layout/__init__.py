from __future__ import annotations

from bedrock.path import element_path


class CollectionLayout:
    """Where a collection's members are declared, which decides how a member path joins the collection path."""

    def member_path(self, path: str, name: str) -> str:
        raise NotImplementedError


class InFileLayout(CollectionLayout):
    """Members written in the declaring file: <path>#<name>, and <path>.<name> one level further in."""

    def member_path(self, path: str, name: str) -> str:
        return element_path(path, name)


IN_FILE = InFileLayout()
