"""`extension.yaml` in `extensions/`: the list of extensions."""

from bedrock.declaration.directory_collection import DirectoryCollectionDeclaration


class ExtensionCollectionDeclaration(DirectoryCollectionDeclaration):
    """The names of the extensions. An extension is read from its own root, not from this list."""

    FILE = "extension.yaml"
