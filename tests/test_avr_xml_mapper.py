import datetime

from lxml import etree

from esf_gateway.domain.avr.avr_document import AvrDocument
from esf_gateway.domain.avr.avr_item import AvrItem
from esf_gateway.domain.avr.party import Party
from esf_gateway.infrastructure.mapping.avr_xml_mapper import AvrXmlMapper

_AWP_NAMESPACE = "v1.awp"


def _build_document() -> AvrDocument:
    return AvrDocument(
        number="AVR-2026-001",
        supplier=Party(
            tin="111111111111",
            name="ТОО Поставщик",
            address="г. Алматы",
            bank="АО Банк",
            bik="BANKKZKX",
            iik="KZ000000000000000001",
        ),
        customer=Party(tin="222222222222", name="ТОО Заказчик"),
        contract_number="DOG-2026-001",
        act_date=datetime.date(2026, 6, 23),
        performed_date=datetime.date(2026, 6, 20),
        items=[
            AvrItem(
                description="Монтажные работы",
                unit="796",
                quantity=2.0,
                price=100000.0,
                amount=200000.0,
            ),
            AvrItem(
                description="Пуско-наладка",
                unit="796",
                quantity=1.0,
                price=50000.10,
                amount=50000.10,
            ),
        ],
    )


def _to_root() -> etree._Element:
    xml = AvrXmlMapper().to_xml(_build_document())
    return etree.fromstring(xml.encode("utf-8"))


def test_root_in_awp_namespace_children_unqualified() -> None:
    root = _to_root()

    assert root.tag == f"{{{_AWP_NAMESPACE}}}awp"
    for child in root:
        assert child.tag == etree.QName(child.tag).localname
        assert "{" not in child.tag


def test_top_level_element_order() -> None:
    root = _to_root()

    top_tags = [child.tag for child in root]
    assert top_tags == [
        "date",
        "number",
        "performedDate",
        "contract",
        "recipients",
        "senders",
        "worksPerformed",
    ]


def test_dates_formatted_dd_mm_yyyy() -> None:
    root = _to_root()

    assert root.find("date").text == "23.06.2026"
    assert root.find("performedDate").text == "20.06.2026"


def test_contract_flag_and_number() -> None:
    contract = _to_root().find("contract")

    assert [c.tag for c in contract] == ["isContract", "number"]
    assert contract.find("isContract").text == "true"
    assert contract.find("number").text == "DOG-2026-001"


def test_recipient_required_fields() -> None:
    recipient = _to_root().find("recipients/recipient")

    assert recipient.find("name").text == "ТОО Заказчик"
    assert recipient.find("nonResident").text == "false"
    assert recipient.find("tin").text == "222222222222"
    assert recipient.find("bankDetails") is None


def test_sender_bank_details() -> None:
    sender = _to_root().find("senders/sender")
    bank_details = sender.find("bankDetails")

    assert bank_details is not None
    assert bank_details.find("bank").text == "АО Банк"
    assert bank_details.find("bik").text == "BANKKZKX"
    assert bank_details.find("iik").text == "KZ000000000000000001"
    assert sender.find("certificateNum") is None


def test_works_performed_totals_equal_sum_of_lines() -> None:
    works_performed = _to_root().find("worksPerformed")

    assert works_performed.find("currencyCode").text == "KZT"
    assert works_performed.find("totalNdsAmount").text == "0"
    assert works_performed.find("totalSumWithoutTax").text == "250000.10"
    assert works_performed.find("totalSumWithTax").text == "250000.10"
    assert works_performed.find("totalTurnoverSize").text == "250000.10"


def test_work_line_non_vat_and_no_float_artifacts() -> None:
    works = _to_root().findall("worksPerformed/works/work")

    assert len(works) == 2
    first = works[0]
    assert first.find("measureUnitCode").text == "796"
    assert first.find("name").text == "Монтажные работы"
    assert first.find("ndsRate").text == "0"
    assert first.find("ndsAmount").text == "0"
    assert first.find("quantity").text == "2"
    assert first.find("sumWithoutTax").text == "200000.00"
    assert first.find("sumWithTax").text == "200000.00"
    assert first.find("turnoverSize").text == "200000.00"
    assert first.find("unitPriceWithoutTax").text == "100000.00"

    second = works[1]
    assert second.find("sumWithoutTax").text == "50000.10"
    assert second.find("unitPriceWithoutTax").text == "50000.10"
