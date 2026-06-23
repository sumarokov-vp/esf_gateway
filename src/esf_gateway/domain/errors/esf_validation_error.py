from esf_gateway.domain.errors.esf_error import EsfError


class EsfValidationError(EsfError):
    """Ошибка форматно-логического контроля (ФЛК) акта в ИС ЭСФ.

    Источник: AwpUploadResult.errorList (документ отклонён, declinedList).
    Каждый элемент — Error(property, errorCode, text). Транслируется в gRPC
    INVALID_ARGUMENT.
    """

    def __init__(self, message: str, error_codes: tuple[str, ...]) -> None:
        super().__init__(message)
        self.error_codes = error_codes
