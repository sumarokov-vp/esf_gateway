class EsfError(Exception):
    """Базовое доменное исключение интеграции с ИС ЭСФ.

    Все ошибки, пересекающие границу инфраструктуры (SOAP-клиент, NCANode),
    оборачиваются в подклассы EsfError. Сетевые/библиотечные детали наружу
    не протекают — transport-слой транслирует эти исключения в gRPC-статусы.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
