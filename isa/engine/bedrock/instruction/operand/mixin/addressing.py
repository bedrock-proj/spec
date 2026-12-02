from __future__ import annotations

from pydantic import BaseModel


class AddressingMixin(BaseModel):
    """An explicit operand that can address memory. The memory-operand number of an access is the place of its operand
    among the operands of the form that have this property, in operand order.
    """
