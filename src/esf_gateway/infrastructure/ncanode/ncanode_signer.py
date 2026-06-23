import httpx

from esf_gateway.domain.errors.signing_error import SigningError


class NcanodeSigner:
    def __init__(
        self,
        base_url: str,
        timeout: float,
        http_client: httpx.Client,
        key_b64: str,
        key_password: str,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._http_client = http_client
        self._key_b64 = key_b64
        self._key_password = key_password

    def sign(self, xml: str) -> str:
        payload = {
            "xml": xml,
            "signers": [
                {
                    "key": self._key_b64,
                    "password": self._key_password,
                }
            ],
        }
        response = self._http_client.post(
            f"{self._base_url}/xml/sign",
            json=payload,
            timeout=self._timeout,
        )
        response.raise_for_status()
        body = response.json()
        return self._extract_signed_xml(body)

    # TODO: сверить разбор ответа с реальным NCANode (блокер №2: ключ ЭЦП + поднятый
    # контейнер). NCANode v3 возвращает {"status", "message", "xml"}; некоторые сборки
    # оборачивают результат в {"result": {"xml": ...}}. Закладываем оба варианта.
    def _extract_signed_xml(self, body: dict[str, object]) -> str:
        result = body.get("result")
        if isinstance(result, dict):
            signed = result.get("xml")
            if isinstance(signed, str):
                return signed
        signed = body.get("xml")
        if isinstance(signed, str):
            return signed
        message = body.get("message")
        raise NcanodeResponseError(message if isinstance(message, str) else str(body))


# NcanodeResponseError — конкретная причина SigningError (нераспознанный/ошибочный
# ответ NCANode). Наследование от доменного SigningError даёт единую трансляцию в
# gRPC INTERNAL без отдельной обработки в transport-слое.
class NcanodeResponseError(SigningError):
    pass
