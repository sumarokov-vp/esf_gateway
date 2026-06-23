import datetime

from pydantic import BaseModel, ConfigDict

from esf_gateway.domain.avr.avr_item import AvrItem
from esf_gateway.domain.avr.party import Party


class AvrDocument(BaseModel):
    """Доменная модель акта выполненных работ (АВР).

    Состав полей выверен по официальной XSD тела акта
    docs/esf-sdk/xsd/AwpV1.xsd для объёма «минимум, неплательщик НДС» (non-VAT).
    Соответствие полей схеме:
      number        -> AbstractAwp.number (номер учётной системы)
      act_date      -> AbstractAwp.date (дата выписки)
      performed_date-> AbstractAwp.performedDate (дата выполнения работ)
      contract_number -> AwpContract.number
      supplier      -> sender (AwpSenderParticipant)
      customer      -> recipient (AwpRecipientParticipant)
      items         -> worksPerformed/works/work (AwpWork)
    """

    model_config = ConfigDict(frozen=True)

    number: str
    supplier: Party
    customer: Party
    contract_number: str
    act_date: datetime.date
    performed_date: datetime.date
    items: list[AvrItem]
