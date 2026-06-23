from types import SimpleNamespace
from typing import Any

import pytest

from esf_gateway.domain.errors.esf_validation_error import EsfValidationError
from esf_gateway.infrastructure.soap.esf_soap_client import EsfSoapClient


class _RecordingService:
    def __init__(self, responses: dict[str, object]) -> None:
        self._responses = responses
        self.calls: dict[str, dict[str, Any]] = {}
        self.call_counts: dict[str, int] = {}

    def _make(self, name: str) -> Any:
        def operation(**kwargs: Any) -> object:
            self.calls[name] = kwargs
            self.call_counts[name] = self.call_counts.get(name, 0) + 1
            return self._responses[name]

        return operation

    def __getattr__(self, name: str) -> Any:
        return self._make(name)


class _FakeClient:
    def __init__(self, service: _RecordingService) -> None:
        self.service = service


def _build_client(
    awp_responses: dict[str, object],
    session_responses: dict[str, object],
) -> tuple[EsfSoapClient, _RecordingService, _RecordingService]:
    client = EsfSoapClient(
        wsdl_url="http://example/awp?wsdl",
        session_wsdl_url="http://example/session?wsdl",
        timeout=30,
        tin="111111111111",
        x509_certificate="CERT",
        signature_type="COMPANY",
        sender_signer_name="Иванов И.И.",
        auto_calculating=False,
    )
    awp_service = _RecordingService(awp_responses)
    session_service = _RecordingService(session_responses)
    client._cached_client = _FakeClient(awp_service)
    client._cached_session_client = _FakeClient(session_service)
    return client, awp_service, session_service


def _accepted_response(awp_id: int) -> object:
    result = SimpleNamespace(awpId=awp_id, number="AVR-1", date="23.06.2026")
    accepted = SimpleNamespace(awpUploadResult=[result])
    declined = SimpleNamespace(awpUploadResult=[])
    return SimpleNamespace(acceptedList=accepted, declinedList=declined)


def _declined_response(error_code: str, text: str) -> object:
    error = SimpleNamespace(property="number", errorCode=error_code, text=text)
    result = SimpleNamespace(errorList=SimpleNamespace(error=[error]))
    accepted = SimpleNamespace(awpUploadResult=[])
    declined = SimpleNamespace(awpUploadResult=[result])
    return SimpleNamespace(acceptedList=accepted, declinedList=declined)


def test_send_avr_builds_upload_envelope_and_creates_session() -> None:
    client, awp_service, session_service = _build_client(
        awp_responses={"uploadAwp": _accepted_response(777)},
        session_responses={"createSession": SimpleNamespace(sessionId="S-1")},
    )

    result = client.send_avr("<awp><Signature/></awp>")

    assert session_service.calls["createSession"] == {
        "tin": "111111111111",
        "x509Certificate": "CERT",
    }
    upload = awp_service.calls["uploadAwp"]
    assert upload["sessionId"] == "S-1"
    assert upload["x509Certificate"] == "CERT"
    awp_info = upload["awpInfoList"]["awpInfo"][0]
    assert awp_info["awpBody"] == "<awp><Signature/></awp>"
    assert awp_info["version"] == "AwpV1"
    assert awp_info["signatureType"] == "COMPANY"
    assert result.registration_number == "777"


def test_send_avr_reuses_session_across_calls() -> None:
    client, _, session_service = _build_client(
        awp_responses={"uploadAwp": _accepted_response(1)},
        session_responses={"createSession": SimpleNamespace(sessionId="S-1")},
    )

    client.send_avr("<awp/>")
    client.send_avr("<awp/>")

    # Сессия создаётся лениво один раз и переиспользуется во втором вызове.
    assert session_service.call_counts["createSession"] == 1
    assert client._session_id == "S-1"


def test_send_avr_raises_validation_error_on_declined_list() -> None:
    client, _, _ = _build_client(
        awp_responses={
            "uploadAwp": _declined_response("FLK_VALITATION_FAILED", "Ошибка ФЛК")
        },
        session_responses={"createSession": SimpleNamespace(sessionId="S-1")},
    )

    with pytest.raises(EsfValidationError) as exc_info:
        client.send_avr("<awp/>")

    assert exc_info.value.error_codes == ("FLK_VALITATION_FAILED",)
    assert "FLK_VALITATION_FAILED" in exc_info.value.message


def test_close_calls_close_session_when_session_open() -> None:
    client, _, session_service = _build_client(
        awp_responses={"uploadAwp": _accepted_response(1)},
        session_responses={
            "createSession": SimpleNamespace(sessionId="S-1"),
            "closeSession": SimpleNamespace(),
        },
    )

    client.send_avr("<awp/>")
    client.close()

    assert session_service.calls["closeSession"] == {"sessionId": "S-1"}
    assert client._session_id is None


def test_change_status_returns_summary_status() -> None:
    summary = SimpleNamespace(status="CONFIRMED")
    change_result = SimpleNamespace(isChanged=True, awpSummary=summary, errorCode=None)
    response = SimpleNamespace(
        resultList=SimpleNamespace(changeStatusResult=[change_result])
    )
    client, awp_service, _ = _build_client(
        awp_responses={"changeStatus": response},
        session_responses={"createSession": SimpleNamespace(sessionId="S-1")},
    )

    status = client.change_status("777", "CONFIRMED")

    assert status == "CONFIRMED"
    action_info = awp_service.calls["changeStatus"]["awpActionInfoList"][
        "awpActionInfo"
    ][0]
    assert action_info["awpId"] == "777"
