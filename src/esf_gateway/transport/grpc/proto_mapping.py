import datetime

from esf_gateway.application.issue_avr.issue_avr_result import IssueAvrResult
from esf_gateway.domain.avr.avr_document import AvrDocument
from esf_gateway.domain.avr.avr_item import AvrItem
from esf_gateway.domain.avr.party import Party
from esf_gateway.v1 import avr_pb2

ACT_DATE_FORMAT = "%d.%m.%Y"


def _party_from_proto(party: avr_pb2.Party) -> Party:
    return Party(
        tin=party.tin,
        name=party.name,
        address=party.address or None,
        bank=party.bank or None,
        bik=party.bik or None,
        iik=party.iik or None,
    )


def _item_from_proto(item: avr_pb2.AvrItem) -> AvrItem:
    return AvrItem(
        description=item.description,
        unit=item.unit,
        quantity=item.quantity,
        price=item.price,
        amount=item.amount,
    )


def request_to_avr_document(request: avr_pb2.IssueAvrRequest) -> AvrDocument:
    return AvrDocument(
        number=request.number,
        supplier=_party_from_proto(request.supplier),
        customer=_party_from_proto(request.customer),
        contract_number=request.contract_number,
        act_date=datetime.datetime.strptime(request.act_date, ACT_DATE_FORMAT).date(),
        performed_date=datetime.datetime.strptime(
            request.performed_date, ACT_DATE_FORMAT
        ).date(),
        items=[_item_from_proto(item) for item in request.items],
    )


def issue_result_to_response(result: IssueAvrResult) -> avr_pb2.IssueAvrResponse:
    return avr_pb2.IssueAvrResponse(
        registration_number=result.registration_number,
        status=result.status,
    )
