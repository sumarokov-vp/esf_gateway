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


def _find(parent: etree._Element, path: str) -> etree._Element:
    """Найти обязательный дочерний элемент, сузив тип Element | None -> Element."""
    el = parent.find(path)
    assert el is not None, f"элемент {path!r} не найден"
    return el


def _text(parent: etree._Element, path: str) -> str | None:
    return _find(parent, path).text


def test_root_in_awp_namespace_children_unqualified() -> None:
    root = _to_root()

    assert root.tag == f"{{{_AWP_NAMESPACE}}}awp"
    for child in root:
        tag = str(child.tag)
        assert tag == etree.QName(tag).localname
        assert "{" not in tag


def test_top_level_element_order() -> None:
    root = _to_root()

    top_tags = [str(child.tag) for child in root]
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

    assert _text(root, "date") == "23.06.2026"
    assert _text(root, "performedDate") == "20.06.2026"


def test_contract_flag_and_number() -> None:
    contract = _find(_to_root(), "contract")

    assert [str(c.tag) for c in contract] == ["isContract", "number"]
    assert _text(contract, "isContract") == "true"
    assert _text(contract, "number") == "DOG-2026-001"


def test_recipient_required_fields() -> None:
    recipient = _find(_to_root(), "recipients/recipient")

    assert _text(recipient, "name") == "ТОО Заказчик"
    assert _text(recipient, "nonResident") == "false"
    assert _text(recipient, "tin") == "222222222222"
    assert recipient.find("bankDetails") is None


def test_sender_bank_details() -> None:
    sender = _find(_to_root(), "senders/sender")
    bank_details = _find(sender, "bankDetails")

    assert _text(bank_details, "bank") == "АО Банк"
    assert _text(bank_details, "bik") == "BANKKZKX"
    assert _text(bank_details, "iik") == "KZ000000000000000001"
    assert sender.find("certificateNum") is None


def test_works_performed_totals_equal_sum_of_lines() -> None:
    works_performed = _find(_to_root(), "worksPerformed")

    assert _text(works_performed, "currencyCode") == "KZT"
    assert _text(works_performed, "totalNdsAmount") == "0"
    assert _text(works_performed, "totalSumWithoutTax") == "250000.10"
    assert _text(works_performed, "totalSumWithTax") == "250000.10"
    assert _text(works_performed, "totalTurnoverSize") == "250000.10"


def test_work_line_non_vat_and_no_float_artifacts() -> None:
    works = _to_root().findall("worksPerformed/works/work")

    assert len(works) == 2
    first = works[0]
    assert _text(first, "measureUnitCode") == "796"
    assert _text(first, "name") == "Монтажные работы"
    assert _text(first, "ndsRate") == "0"
    assert _text(first, "ndsAmount") == "0"
    assert _text(first, "quantity") == "2"
    assert _text(first, "sumWithoutTax") == "200000.00"
    assert _text(first, "sumWithTax") == "200000.00"
    assert _text(first, "turnoverSize") == "200000.00"
    assert _text(first, "unitPriceWithoutTax") == "100000.00"

    second = works[1]
    assert _text(second, "sumWithoutTax") == "50000.10"
    assert _text(second, "unitPriceWithoutTax") == "50000.10"
