from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ESF_BASE_URL_BY_ENVIRONMENT: dict[str, str] = {
    "test": "https://test3.esf.kgd.gov.kz:8443",
    "prod": "https://esf.gov.kz:8443",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="ESF_GATEWAY_",
        extra="ignore",
    )

    esf_environment: Literal["test", "prod"] = "test"
    esf_base_url: str | None = None
    esf_wsdl_url: str | None = None
    esf_session_wsdl_url: str | None = None
    esf_timeout_seconds: float = 30
    esf_poll_interval_seconds: float = 3
    esf_poll_timeout_seconds: float = 120

    # Идентичность отправителя в ИС ЭСФ (передаётся в createSession/uploadAwp).
    esf_tin: str = ""
    esf_x509_certificate: str = ""
    esf_signature_type: Literal["COMPANY", "OPERATOR"] = "COMPANY"
    esf_sender_signer_name: str = ""
    esf_auto_calculating: bool = False

    ncanode_base_url: str = "http://ncanode:14579"
    ncanode_timeout_seconds: float = 30
    ncanode_key_b64: str = ""
    ncanode_key_password: str = ""

    grpc_host: str = "0.0.0.0"
    grpc_port: int = 50051
    grpc_max_workers: int = 10

    esf_use_fakes: bool = False

    @model_validator(mode="after")
    def _resolve_urls(self) -> "Settings":
        if self.esf_base_url is None:
            self.esf_base_url = _ESF_BASE_URL_BY_ENVIRONMENT[self.esf_environment]
        if self.esf_wsdl_url is None:
            # WSDL АВР подтверждён по публичному SDK/контуру (см. docs/esf-sdk/README.md):
            # /esf-web/ws/api1/AwpWebService?wsdl
            self.esf_wsdl_url = f"{self.esf_base_url}/esf-web/ws/api1/AwpWebService?wsdl"
        if self.esf_session_wsdl_url is None:
            # WSDL отдельного сервиса сессий (createSession/closeSession), см.
            # docs/esf-sdk/README.md: /esf-web/ws/api1/SessionService.
            self.esf_session_wsdl_url = (
                f"{self.esf_base_url}/esf-web/ws/api1/SessionService?wsdl"
            )
        return self

    @model_validator(mode="after")
    def _require_signing_key_in_real_mode(self) -> "Settings":
        # Fail-fast: в боевом режиме (esf_use_fakes=False) подпись делается реальным
        # ключом ЭЦП через NCANode. Без ключа сервис всё равно нерабочий — лучше упасть
        # на старте с понятной ошибкой, чем в рантайме при первом запросе (см. todo 022).
        if not self.esf_use_fakes and (
            not self.ncanode_key_b64 or not self.ncanode_key_password
        ):
            raise ValueError(
                "В боевом режиме (ESF_GATEWAY_ESF_USE_FAKES=false) обязательны "
                "ESF_GATEWAY_NCANODE_KEY_B64 и ESF_GATEWAY_NCANODE_KEY_PASSWORD. "
                "Для локального прогона без ключа выставьте ESF_GATEWAY_ESF_USE_FAKES=true."
            )
        return self
