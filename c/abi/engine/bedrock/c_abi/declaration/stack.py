"""`stack.yaml`: the numbers of the call stack, in bytes."""

from bedrock.declaration.directory import DirectoryDeclaration


class CallStackDeclaration(DirectoryDeclaration):
    """The stack numbers the calling convention uses: alignment, argument slot, first argument and red zone."""

    FILE = "stack.yaml"

    alignment: int
    argument_slot: int
    first_argument: int
    red_zone: int
