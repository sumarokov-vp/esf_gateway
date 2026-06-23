from collections.abc import Callable
from typing import Literal, Protocol

import httpx
import zeep
from zeep.exceptions import Fault, TransportError
from zeep.transports import Transport

from esf_gateway.application.issue_avr.issue_avr_result import IssueAvrResult
from esf_gateway.domain.errors.esf_authentication_error import EsfAuthenticationError
from esf_gateway.domain.errors.esf_business_error import EsfBusinessError
from esf_gateway.domain.errors.esf_timeout_error import EsfTimeoutError
from esf_gateway.domain.errors.esf_unavailable_error import EsfUnavailableError
from esf_gateway.domain.errors.esf_validation_error import EsfValidationError

# Имена SOAP Fault'ов из docs/esf-sdk/AwpWebService.wsdl (wsdl:fault name).
_ACCESS_DENIED_FAULT = "AccessDeniedException"
_BUSINESS_FAULT = "BusinessException"
_SESSION_CLOSED_FAULT = "SessionClosedException"
_OCSP_FAULT_PREFIX = "TrustyOCSP"

_AWP_VERSION = "AwpV1"


class SoapEndpoint(Protocol):
    # Минимальная поверхность zeep.Client, которую использует клиент: доступ к
    # операциям через .service.<operation>(**kwargs). Protocol на стороне
    # потребителя позволяет подменять zeep.Client в тестах без утечки типов.
    # Read-only (property) — чтобы тип service был ковариантным.
    @property
    def service(self) -> object: ...


class EsfSoapClient:
    def __init__(
        self,
        wsdl_url: str,
        session_wsdl_url: str,
        timeout: float,
        tin: str,
        x509_certificate: str,
        signature_type: Literal["COMPANY", "OPERATOR"],
        sender_signer_name: str,
        auto_calculating: bool,
    ) -> None:
        self._wsdl_url = wsdl_url
        self._session_wsdl_url = session_wsdl_url
        self._timeout = timeout
        self._tin = tin
        self._x509_certificate = x509_certificate
        self._signature_type = signature_type
        self._sender_signer_name = sender_signer_name
        self._auto_calculating = auto_calculating
        self._cached_client: SoapEndpoint | None = None
        self._cached_session_client: SoapEndpoint | None = None
        self._session_id: str | None = None

    def _build_transport(self) -> Transport:
        timeout_seconds = int(self._timeout)
        return Transport(timeout=timeout_seconds, operation_timeout=timeout_seconds)

    @property
    def _client(self) -> SoapEndpoint:
        endpoint = self._cached_client
        if endpoint is None:
            endpoint = zeep.Client(
                wsdl=self._wsdl_url, transport=self._build_transport()
            )
            self._cached_client = endpoint
        return endpoint

    @property
    def _session_client(self) -> SoapEndpoint:
        # Клиент строится по live-URL (docs/esf-sdk/README.md); офлайн-копия WSDL
        # лежит в docs/esf-sdk/SessionService.wsdl для референса. В тестах мокается.
        endpoint = self._cached_session_client
        if endpoint is None:
            endpoint = zeep.Client(
                wsdl=self._session_wsdl_url, transport=self._build_transport()
            )
            self._cached_session_client = endpoint
        return endpoint

    def _operation(self, endpoint: SoapEndpoint, name: str) -> Callable[..., object]:
        operation = getattr(endpoint.service, name)
        if not callable(operation):
            raise EsfBusinessError(f"Операция {name} недоступна в WSDL ИС ЭСФ")
        return operation

    def _ensure_session(self) -> str:
        if self._session_id is None:
            self._session_id = self._create_session()
        return self._session_id

    def _create_session(self) -> str:
        # Поля CreateSessionRequest подтверждены README (tin, x509Certificate).
        # TODO блокер №2: сверить имя операции/поля ответа (sessionId) на тест-контуре.
        response = self._call(
            self._operation(self._session_client, "createSession"),
            tin=self._tin,
            x509Certificate=self._x509_certificate,
        )
        session_id = getattr(response, "sessionId", None)
        if not isinstance(session_id, str) or not session_id:
            raise EsfAuthenticationError(
                "ИС ЭСФ не вернула sessionId при создании сессии"
            )
        return session_id

    def _close_session(self) -> None:
        if self._session_id is None:
            return
        # TODO блокер №2: сверить имя операции closeSession и форму ответа.
        self._call(
            self._operation(self._session_client, "closeSession"),
            sessionId=self._session_id,
        )
        self._session_id = None

    def send_avr(self, signed_xml: str) -> IssueAvrResult:
        session_id = self._ensure_session()
        # signature vs awpBody: NCANode отдаёт enveloped-подпись ВНУТРИ XML
        # (<...><Signature/></...>), поэтому подписанный XML целиком кладём в awpBody.
        # TODO блокер №2: подтвердить, нужно ли отдельно заполнять поле signature
        #   (detached-подпись) — в WSDL AwpUploadInfo оно обязательно (minOccurs=1).
        #   senderSignerName/autoCalculating присутствуют в README, но НЕ в этом WSDL —
        #   передаём только то, что есть в схеме AwpUploadInfo.
        awp_info: dict[str, object] = {
            "awpBody": signed_xml,
            "version": _AWP_VERSION,
            "signature": "",
            "signatureType": self._signature_type,
        }
        response = self._upload(awp_info, session_id)
        return self._parse_upload_response(response)

    def _upload(self, awp_info: dict[str, object], session_id: str) -> object:
        return self._call(
            self._operation(self._client, "uploadAwp"),
            awpInfoList={"awpInfo": [awp_info]},
            x509Certificate=self._x509_certificate,
            sessionId=session_id,
        )

    def _parse_upload_response(self, response: object) -> IssueAvrResult:
        declined = _results_of(response, "declinedList")
        if declined:
            raise self._validation_error(declined)
        accepted = _results_of(response, "acceptedList")
        if not accepted:
            raise EsfBusinessError(
                "ИС ЭСФ не вернула ни принятых, ни отклонённых результатов uploadAwp"
            )
        result = accepted[0]
        # TODO блокер №2: registration_number в ответе uploadAwp отсутствует
        #   (AwpUploadResult: awpId/number/date). Регистрационный номер появляется
        #   позже (queryViewAwp/AwpInfo.registrationNumber). Пока используем awpId как
        #   идентификатор регистрации; статус на этом шаге системой не возвращается.
        registration_number = _str_field(result, "awpId")
        return IssueAvrResult(
            registration_number=registration_number,
            status="DELIVERED",
        )

    def _validation_error(self, declined: list[object]) -> EsfValidationError:
        codes: list[str] = []
        messages: list[str] = []
        for result in declined:
            for error in _errors_of(result):
                code = _str_field(error, "errorCode")
                text = _str_field(error, "text")
                if code:
                    codes.append(code)
                messages.append(f"{code}: {text}".strip(": "))
        detail = "; ".join(m for m in messages if m) or "ошибка валидации акта"
        return EsfValidationError(detail, tuple(codes))

    def get_status(self, registration_number: str) -> str:
        session_id = self._ensure_session()
        # queryAwpStatusById принимает idList.id (xs:long awpId). registration_number
        # из Protocol'а трактуем как awpId.
        # TODO блокер №2: сверить, что наружу пробрасывается именно awpId, а не
        #   текстовый регистрационный номер ИС ЭСФ.
        response = self._call(
            self._operation(self._client, "queryAwpStatusById"),
            idList={"id": [registration_number]},
            sessionId=session_id,
        )
        summaries = _children(response, "awpSummaryList", "awpSummary")
        if not summaries:
            raise EsfBusinessError(
                f"ИС ЭСФ не вернула статус для акта {registration_number}"
            )
        return _str_field(summaries[0], "status")

    def change_status(self, registration_number: str, target_status: str) -> str:
        session_id = self._ensure_session()
        # changeStatus ожидает awpActionInfo с подписанным awpActionBody (XML действия).
        # TODO блокер №2: формирование/подпись awpActionBody и маппинг target_status в
        #   AwpActionType (CONFIRM/DECLINE/REVOKE/...) выверяются на тест-контуре.
        action_info: dict[str, object] = {
            "awpVersion": _AWP_VERSION,
            "awpId": registration_number,
            "signature": "",
            "signatureType": self._signature_type,
        }
        response = self._call(
            self._operation(self._client, "changeStatus"),
            awpActionInfoList={"awpActionInfo": [action_info]},
            sessionId=session_id,
        )
        results = _children(response, "resultList", "changeStatusResult")
        if not results:
            raise EsfBusinessError(
                f"ИС ЭСФ не вернула результат смены статуса для {registration_number}"
            )
        result = results[0]
        if not getattr(result, "isChanged", False):
            error_code = _str_field(result, "errorCode")
            raise EsfBusinessError(
                f"Статус акта {registration_number} не изменён: {error_code}".strip()
            )
        summary = getattr(result, "awpSummary", None)
        return _str_field(summary, "status")

    def close(self) -> None:
        self._close_session()

    def _call(self, operation: Callable[..., object], **kwargs: object) -> object:
        # Граница инфраструктуры: единственное место, где низкоуровневые ошибки
        # zeep оборачиваются в доменную таксономию. Дальше наружу уходят только
        # EsfError-подклассы — сетевые/SOAP-детали не протекают.
        try:
            return operation(**kwargs)
        except Fault as fault:
            raise self._translate_fault(fault) from fault
        except httpx.TimeoutException as timeout:
            raise EsfTimeoutError(str(timeout)) from timeout
        except (TransportError, httpx.TransportError) as transport:
            raise EsfUnavailableError(str(transport)) from transport

    def _translate_fault(self, fault: Fault) -> Exception:
        name = fault.code or ""
        message = fault.message or name
        if _ACCESS_DENIED_FAULT in name or _SESSION_CLOSED_FAULT in name:
            return EsfAuthenticationError(message)
        if _OCSP_FAULT_PREFIX in name:
            return EsfUnavailableError(message)
        if _BUSINESS_FAULT in name:
            return EsfBusinessError(message)
        # TODO блокер №2: на живом контуре уточнить, как zeep отдаёт code для каждого
        #   Fault (имя элемента vs QName). Неизвестный Fault считаем бизнес-отказом.
        return EsfBusinessError(message)


def _results_of(response: object, list_name: str) -> list[object]:
    return _children(response, list_name, "awpUploadResult")


def _errors_of(result: object) -> list[object]:
    return _children(result, "errorList", "error")


def _children(parent: object, container: str, item: str) -> list[object]:
    holder = getattr(parent, container, None)
    if holder is None:
        return []
    items = getattr(holder, item, None)
    if items is None:
        return []
    if isinstance(items, list):
        return items
    return [items]


def _str_field(obj: object, field: str) -> str:
    value = getattr(obj, field, None)
    if value is None:
        return ""
    return str(value)
