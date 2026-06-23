from esf_gateway.application.issue_avr.issue_avr_result import IssueAvrResult


class FakeEsfClient:
    def send_avr(self, signed_xml: str) -> IssueAvrResult:
        return IssueAvrResult(registration_number="TEST-0001", status="DELIVERED")

    def get_status(self, registration_number: str) -> str:
        return "DELIVERED"

    def change_status(self, registration_number: str, target_status: str) -> str:
        return target_status
