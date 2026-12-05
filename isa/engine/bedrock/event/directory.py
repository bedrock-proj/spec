"""The event directory of a component."""

from bedrock.declaration.tree.node.group import GroupNode
from bedrock.event.classes import EventClasses
from bedrock.event.error_code import ErrorCodes
from bedrock.event.frame import Frame
from bedrock.event.frame.type import FrameTypes


class EventDirectory(GroupNode):
    directory_name = "event"
    contents = (
        Frame,
        EventClasses,
        ErrorCodes,
        FrameTypes,
    )
