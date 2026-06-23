from esf_gateway.application.issue_avr.issue_avr_result import IssueAvrResult
from esf_gateway.application.issue_avr.protocols.i_avr_signer import AvrSigner
from esf_gateway.application.issue_avr.protocols.i_avr_xml_mapper import AvrXmlMapper
from esf_gateway.application.issue_avr.protocols.i_esf_client import EsfClient
from esf_gateway.domain.avr.avr_document import AvrDocument


class IssueAvr:
    def __init__(self, mapper: AvrXmlMapper, signer: AvrSigner, esf: EsfClient) -> None:
        self._mapper = mapper
        self._signer = signer
        self._esf = esf

    def execute(self, document: AvrDocument) -> IssueAvrResult:
        xml = self._mapper.to_xml(document)
        signed = self._signer.sign(xml)
        return self._esf.send_avr(signed)
