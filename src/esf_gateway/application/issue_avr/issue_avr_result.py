from pydantic import BaseModel, ConfigDict


class IssueAvrResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    registration_number: str
    status: str
