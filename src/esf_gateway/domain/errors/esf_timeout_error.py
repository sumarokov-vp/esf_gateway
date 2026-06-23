from esf_gateway.domain.errors.esf_error import EsfError


class EsfTimeoutError(EsfError):
    """Истёк таймаут обращения к ИС ЭСФ.

    Источник: таймаут транспортного слоя zeep/httpx. Транслируется в gRPC
    DEADLINE_EXCEEDED.
    """
