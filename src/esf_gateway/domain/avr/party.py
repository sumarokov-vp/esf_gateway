from pydantic import BaseModel, ConfigDict


class Party(BaseModel):
    model_config = ConfigDict(frozen=True)

    bin_iin: str
    name: str
