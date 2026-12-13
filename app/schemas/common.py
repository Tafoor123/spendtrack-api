from decimal import Decimal
from typing import Annotated

from pydantic import Field, PlainSerializer

MoneyIn = Annotated[
    Decimal, Field(gt=0, max_digits=12, decimal_places=2, examples=["24.99"])
]

MoneyOut = Annotated[
    Decimal, PlainSerializer(lambda value: float(value), return_type=float)
]
