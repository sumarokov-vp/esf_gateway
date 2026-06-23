from pydantic import BaseModel, ConfigDict


class AvrItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    description: str
    unit: str
    quantity: float
    price: float
    amount: float
