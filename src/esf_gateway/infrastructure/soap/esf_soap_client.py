import zeep
from zeep.transports import Transport

from esf_gateway.application.issue_avr.issue_avr_result import IssueAvrResult


class EsfSoapClient:
    def __init__(self, wsdl_url: str, timeout: float) -> None:
        self._wsdl_url = wsdl_url
        self._timeout = timeout
        self._cached_client: zeep.Client | None = None

    @property
    def _client(self) -> zeep.Client:
        if self._cached_client is None:
            timeout_seconds = int(self._timeout)
            transport = Transport(timeout=timeout_seconds, operation_timeout=timeout_seconds)
            self._cached_client = zeep.Client(wsdl=self._wsdl_url, transport=transport)
        return self._cached_client

    def _authenticate(self) -> str:
        """Получение тикета сессии ИС ЭСФ.

        Аутентификация выполняется по сертификату ГОСТ-2015 (РК): подпись
        challenge/запроса на получение тикета и обмен его на идентификатор
        активной сессии. Реальная схема обмена и имена операций неизвестны до
        получения WSDL/доступа к контуру — задача 017.
        """
        raise NotImplementedError("реальные SOAP-вызовы — задача 017")

    def send_avr(self, signed_xml: str) -> IssueAvrResult:
        raise NotImplementedError("реальные SOAP-вызовы — задача 017")

    def get_status(self, registration_number: str) -> str:
        raise NotImplementedError("реальные SOAP-вызовы — задача 017")

    def change_status(self, registration_number: str, target_status: str) -> str:
        raise NotImplementedError("реальные SOAP-вызовы — задача 017")
