from esf_gateway.domain.errors.esf_error import EsfError


class EsfUnavailableError(EsfError):
    """ИС ЭСФ недоступна (сетевая ошибка, HTTP 5xx, недоступность OCSP).

    Источники: zeep TransportError, ошибки соединения; SOAP Fault'ы
    TrustyOCSP*Exception (служба проверки сертификатов недоступна).
    Транслируется в gRPC UNAVAILABLE.
    """
