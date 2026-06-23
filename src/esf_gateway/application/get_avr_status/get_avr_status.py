from esf_gateway.application.get_avr_status.protocols.i_esf_client import EsfStatusReader


class GetAvrStatus:
    def __init__(self, esf: EsfStatusReader) -> None:
        self._esf = esf

    def execute(self, registration_number: str) -> str:
        return self._esf.get_status(registration_number)
