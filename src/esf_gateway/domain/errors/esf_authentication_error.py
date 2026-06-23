from esf_gateway.domain.errors.esf_error import EsfError


class EsfAuthenticationError(EsfError):
    """Отказ аутентификации/авторизации в ИС ЭСФ.

    Источники (SOAP Fault): AccessDeniedFault (нет прав на операцию),
    SessionClosedFault (сессия закрыта/истекла и не удалось переавторизоваться).
    Транслируется в gRPC UNAUTHENTICATED.
    """
