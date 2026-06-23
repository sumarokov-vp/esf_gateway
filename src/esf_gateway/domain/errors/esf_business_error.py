from esf_gateway.domain.errors.esf_error import EsfError


class EsfBusinessError(EsfError):
    """Бизнес-отказ ИС ЭСФ (некорректное состояние/действие).

    Источник (SOAP Fault): BusinessFault. Сюда же относятся бизнес-отказы
    смены статуса (changeStatus вернул isChanged=false с errorCode).
    Транслируется в gRPC FAILED_PRECONDITION.
    """
