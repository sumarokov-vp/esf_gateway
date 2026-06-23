import grpc
import pytest

from esf_gateway.domain.errors.esf_authentication_error import EsfAuthenticationError
from esf_gateway.domain.errors.esf_business_error import EsfBusinessError
from esf_gateway.domain.errors.esf_error import EsfError
from esf_gateway.domain.errors.esf_timeout_error import EsfTimeoutError
from esf_gateway.domain.errors.esf_unavailable_error import EsfUnavailableError
from esf_gateway.domain.errors.esf_validation_error import EsfValidationError
from esf_gateway.domain.errors.signing_error import SigningError
from esf_gateway.infrastructure.ncanode.ncanode_signer import NcanodeResponseError
from esf_gateway.transport.grpc.error_mapping import status_code_for

_CASES: list[tuple[EsfError, grpc.StatusCode]] = [
    (
        EsfValidationError("ФЛК", ("FLK_VALITATION_FAILED",)),
        grpc.StatusCode.INVALID_ARGUMENT,
    ),
    (EsfAuthenticationError("нет доступа"), grpc.StatusCode.UNAUTHENTICATED),
    (EsfBusinessError("неверный статус"), grpc.StatusCode.FAILED_PRECONDITION),
    (EsfTimeoutError("таймаут"), grpc.StatusCode.DEADLINE_EXCEEDED),
    (EsfUnavailableError("OCSP недоступен"), grpc.StatusCode.UNAVAILABLE),
    (SigningError("ошибка подписи"), grpc.StatusCode.INTERNAL),
    (NcanodeResponseError("плохой ответ"), grpc.StatusCode.INTERNAL),
]


@pytest.mark.parametrize(("error", "expected"), _CASES)
def test_status_code_for_maps_known_errors(
    error: EsfError, expected: grpc.StatusCode
) -> None:
    assert status_code_for(error) == expected


def test_status_code_for_unknown_esf_error_defaults_to_internal() -> None:
    assert status_code_for(EsfError("неизвестная ошибка")) == grpc.StatusCode.INTERNAL
