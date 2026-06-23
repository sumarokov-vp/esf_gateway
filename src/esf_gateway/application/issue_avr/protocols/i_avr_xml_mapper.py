from typing import Protocol

from esf_gateway.domain.avr.avr_document import AvrDocument


class AvrXmlMapper(Protocol):
    def to_xml(self, document: AvrDocument) -> str: ...
