"""`stack.yaml`: the numbers of the call stack, in bytes."""

from bedrock.declaration.main import Declaration


class CallStackDeclaration(Declaration):
    """The stack numbers the calling convention uses: alignment, argument slot, first argument and red zone."""

    alignment: int
    argument_slot: int
    first_argument: int
    red_zone: int
