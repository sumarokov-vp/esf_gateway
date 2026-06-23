import datetime

from pydantic import BaseModel, ConfigDict

from esf_gateway.domain.avr.avr_item import AvrItem
from esf_gateway.domain.avr.party import Party


class AvrDocument(BaseModel):
    """Доменная модель акта выполненных работ (АВР).

    ВНИМАНИЕ: состав полей подлежит ревизии после получения XML-схемы КГД
    (блокер №1). Текущий каркас построен по черновому avr.proto и может быть
    дополнен/изменён, когда станет известна точная структура акта в ИС ЭСФ.
    """

    model_config = ConfigDict(frozen=True)

    supplier: Party
    customer: Party
    contract_number: str
    act_date: datetime.date
    items: list[AvrItem]
