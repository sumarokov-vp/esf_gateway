from esf_gateway.application.change_avr_status.protocols.i_esf_client import (
    EsfStatusChanger,
)


class ChangeAvrStatus:
    def __init__(self, esf: EsfStatusChanger) -> None:
        self._esf = esf

    def execute(self, registration_number: str, target_status: str) -> str:
        return self._esf.change_status(registration_number, target_status)
