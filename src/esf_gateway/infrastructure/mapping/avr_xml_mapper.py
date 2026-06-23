"""Маппер доменной модели АВР в XML тела акта (awpBody).

Реализация строго по официальной XSD: docs/esf-sdk/xsd/AwpV1.xsd
(namespace тела акта — "v1.awp", базовый тип — abstractAwp.awp).

Объём — «минимум для неплательщика НДС» (non-VAT): ndsRate/ndsAmount = 0,
sumWithTax = sumWithoutTax = turnoverSize = стоимость без налога.

ВНИМАНИЕ: точная сериализация namespace тела акта (корень с префиксом
`<v1:awp xmlns:v1="v1.awp">` против default `xmlns="v1.awp"`) и полный
состав обязательных полей подлежат подтверждению на живом тест-контуре
test3.esf.kgd.gov.kz (зависит от блокера №2, см. todo 026).
"""

from decimal import Decimal, ROUND_HALF_UP

from lxml import etree

from esf_gateway.domain.avr.avr_document import AvrDocument
from esf_gateway.domain.avr.avr_item import AvrItem
from esf_gateway.domain.avr.party import Party

_AWP_NAMESPACE = "v1.awp"
_DATE_FORMAT = "%d.%m.%Y"
_CURRENCY_CODE = "KZT"
_NDS_RATE = "0"
_NDS_AMOUNT = "0"
_TOTAL_NDS_AMOUNT = "0"
_NON_RESIDENT = "false"
_MONEY_QUANT = Decimal("0.01")


class AvrXmlMapper:
    def to_xml(self, document: AvrDocument) -> str:
        root = etree.Element(f"{{{_AWP_NAMESPACE}}}awp", nsmap={"v1": _AWP_NAMESPACE})

        self._text(root, "date", document.act_date.strftime(_DATE_FORMAT))
        self._text(root, "number", document.number)
        self._text(root, "performedDate", document.performed_date.strftime(_DATE_FORMAT))

        self._append_contract(root, document.contract_number)
        self._append_recipients(root, document.customer)
        self._append_senders(root, document.supplier)
        self._append_works_performed(root, document)

        return etree.tostring(root, encoding="unicode")

    def _append_contract(self, root: etree._Element, contract_number: str) -> None:
        contract = etree.SubElement(root, "contract")
        has_contract = bool(contract_number)
        self._text(contract, "isContract", "true" if has_contract else "false")
        if has_contract:
            self._text(contract, "number", contract_number)

    def _append_recipients(self, root: etree._Element, customer: Party) -> None:
        recipients = etree.SubElement(root, "recipients")
        recipient = etree.SubElement(recipients, "recipient")
        if customer.address:
            self._text(recipient, "address", customer.address)
        if customer.tin:
            self._text(recipient, "tin", customer.tin)
        self._append_bank_details(recipient, customer)
        self._text(recipient, "name", customer.name)
        self._text(recipient, "nonResident", _NON_RESIDENT)

    def _append_senders(self, root: etree._Element, supplier: Party) -> None:
        senders = etree.SubElement(root, "senders")
        sender = etree.SubElement(senders, "sender")
        if supplier.address:
            self._text(sender, "address", supplier.address)
        if supplier.tin:
            self._text(sender, "tin", supplier.tin)
        self._append_bank_details(sender, supplier)
        self._text(sender, "name", supplier.name)

    def _append_bank_details(self, parent: etree._Element, party: Party) -> None:
        if not (party.bank or party.bik or party.iik):
            return
        bank_details = etree.SubElement(parent, "bankDetails")
        if party.bank:
            self._text(bank_details, "bank", party.bank)
        if party.bik:
            self._text(bank_details, "bik", party.bik)
        if party.iik:
            self._text(bank_details, "iik", party.iik)

    def _append_works_performed(
        self, root: etree._Element, document: AvrDocument
    ) -> None:
        total = sum(
            (self._money(item.amount) for item in document.items), Decimal("0.00")
        )

        works_performed = etree.SubElement(root, "worksPerformed")
        self._text(works_performed, "currencyCode", _CURRENCY_CODE)
        self._text(works_performed, "totalNdsAmount", _TOTAL_NDS_AMOUNT)
        self._text(works_performed, "totalSumWithTax", self._format(total))
        self._text(works_performed, "totalSumWithoutTax", self._format(total))
        self._text(works_performed, "totalTurnoverSize", self._format(total))

        works = etree.SubElement(works_performed, "works")
        for item in document.items:
            self._append_work(works, item)

    def _append_work(self, works: etree._Element, item: AvrItem) -> None:
        amount = self._money(item.amount)

        work = etree.SubElement(works, "work")
        if item.unit:
            self._text(work, "measureUnitCode", item.unit)
        self._text(work, "name", item.description)
        self._text(work, "ndsAmount", _NDS_AMOUNT)
        self._text(work, "ndsRate", _NDS_RATE)
        self._text(work, "quantity", self._format_quantity(item.quantity))
        self._text(work, "sumWithTax", self._format(amount))
        self._text(work, "sumWithoutTax", self._format(amount))
        self._text(work, "turnoverSize", self._format(amount))
        self._text(work, "unitPriceWithoutTax", self._format(self._money(item.price)))

    def _text(self, parent: etree._Element, tag: str, value: str) -> None:
        element = etree.SubElement(parent, tag)
        element.text = value

    def _money(self, value: float) -> Decimal:
        return Decimal(str(value)).quantize(_MONEY_QUANT, rounding=ROUND_HALF_UP)

    def _format(self, value: Decimal) -> str:
        return f"{value:.2f}"

    def _format_quantity(self, value: float) -> str:
        decimal_value = Decimal(str(value)).normalize()
        if decimal_value == decimal_value.to_integral_value():
            return str(decimal_value.to_integral_value())
        return format(decimal_value, "f")
