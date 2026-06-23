"""Заглушка маппера AvrDocument → XML для сквозного прогона каркаса."""

import xml.etree.ElementTree as ET

from esf_gateway.domain.avr.avr_document import AvrDocument
from esf_gateway.domain.avr.avr_item import AvrItem


class StubAvrXmlMapper:
    """ЗАГЛУШКА для сквозного прогона до снятия блокера №1 (нет XML-схемы КГД).

    Реальный маппер — задача 016.

    Возвращает минимальный XML со структурой <avr>, содержащий данные
    поставщика, заказчика, реквизиты договора и позиции акта.
    Корневой тег <avr> является условным — не соответствует схеме КГД.
    """

    def to_xml(self, document: AvrDocument) -> str:
        root = ET.Element("avr")

        supplier_el = ET.SubElement(root, "supplier")
        ET.SubElement(supplier_el, "bin_iin").text = document.supplier.bin_iin
        ET.SubElement(supplier_el, "name").text = document.supplier.name

        customer_el = ET.SubElement(root, "customer")
        ET.SubElement(customer_el, "bin_iin").text = document.customer.bin_iin
        ET.SubElement(customer_el, "name").text = document.customer.name

        ET.SubElement(root, "contract_number").text = document.contract_number
        ET.SubElement(root, "act_date").text = document.act_date.isoformat()

        items_el = ET.SubElement(root, "items")
        item: AvrItem
        for item in document.items:
            item_el = ET.SubElement(items_el, "item")
            ET.SubElement(item_el, "description").text = item.description
            ET.SubElement(item_el, "unit").text = item.unit
            ET.SubElement(item_el, "quantity").text = str(item.quantity)
            ET.SubElement(item_el, "price").text = str(item.price)
            ET.SubElement(item_el, "amount").text = str(item.amount)

        return ET.tostring(root, encoding="unicode", xml_declaration=False)
