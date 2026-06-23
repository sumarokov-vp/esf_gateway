from pydantic import BaseModel, ConfigDict


class Party(BaseModel):
    model_config = ConfigDict(frozen=True)

    tin: str
    name: str
    address: str | None = None
    bank: str | None = None
    bik: str | None = None
    iik: str | None = None
