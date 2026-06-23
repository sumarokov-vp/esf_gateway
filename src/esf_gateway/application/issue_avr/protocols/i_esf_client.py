from typing import Protocol

from esf_gateway.application.issue_avr.issue_avr_result import IssueAvrResult


class EsfClient(Protocol):
    def send_avr(self, signed_xml: str) -> IssueAvrResult: ...
