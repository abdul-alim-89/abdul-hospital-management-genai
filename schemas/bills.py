from enum import Enum
from pydantic import BaseModel, Field
from decimal import Decimal

class BillStatus(str, Enum):
    DRAFT = "DRAFT"
    FINALIZED = "FINALIZED"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    VOID = "VOID"

class BillDiscount(BaseModel):
    discount: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )