import datetime

from esf_gateway.application.issue_avr.issue_avr import IssueAvr
from esf_gateway.application.issue_avr.issue_avr_result import IssueAvrResult
from esf_gateway.domain.avr.avr_document import AvrDocument
from esf_gateway.domain.avr.avr_item import AvrItem
from esf_gateway.domain.avr.party import Party
from esf_gateway.infrastructure.mapping.stub_avr_xml_mapper import StubAvrXmlMapper
from esf_gateway.infrastructure.ncanode.fake_signer import FakeSigner
from esf_gateway.infrastructure.soap.fake_esf_client import FakeEsfClient


def test_issue_avr_wires_graph_end_to_end() -> None:
    issue = IssueAvr(StubAvrXmlMapper(), FakeSigner(), FakeEsfClient())

    document = AvrDocument(
        number="AVR-2026-001",
        supplier=Party(tin="111111111111", name="ТОО Поставщик"),
        customer=Party(tin="222222222222", name="ТОО Заказчик"),
        contract_number="DOG-2026-001",
        act_date=datetime.date(2026, 6, 23),
        performed_date=datetime.date(2026, 6, 23),
        items=[
            AvrItem(
                description="Монтажные работы",
                unit="усл.",
                quantity=1.0,
                price=100000.0,
                amount=100000.0,
            )
        ],
    )

    result = issue.execute(document)

    assert isinstance(result, IssueAvrResult)
    assert result.registration_number
    assert result.status
