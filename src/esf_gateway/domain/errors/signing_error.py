from esf_gateway.domain.errors.esf_error import EsfError


class SigningError(EsfError):
    """Ошибка подписи документа через NCANode.

    Источник: NCANode вернул не-успешный ответ или нераспознаваемое тело
    (см. NcanodeSigner). Это внутренняя ошибка шлюза (ключ/криптоядро), а не
    вина клиента — транслируется в gRPC INTERNAL.
    """
