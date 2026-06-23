import grpc

from esf_gateway.domain.errors.esf_authentication_error import EsfAuthenticationError
from esf_gateway.domain.errors.esf_business_error import EsfBusinessError
from esf_gateway.domain.errors.esf_error import EsfError
from esf_gateway.domain.errors.esf_timeout_error import EsfTimeoutError
from esf_gateway.domain.errors.esf_unavailable_error import EsfUnavailableError
from esf_gateway.domain.errors.esf_validation_error import EsfValidationError
from esf_gateway.domain.errors.signing_error import SigningError

# Реестр трансляции доменных исключений в gRPC-статусы. Порядок не важен:
# выбирается точный тип. Подклассы (NcanodeResponseError) накрываются базовым.
_STATUS_BY_ERROR: tuple[tuple[type[EsfError], grpc.StatusCode], ...] = (
    (EsfValidationError, grpc.StatusCode.INVALID_ARGUMENT),
    (EsfAuthenticationError, grpc.StatusCode.UNAUTHENTICATED),
    (EsfBusinessError, grpc.StatusCode.FAILED_PRECONDITION),
    (EsfTimeoutError, grpc.StatusCode.DEADLINE_EXCEEDED),
    (EsfUnavailableError, grpc.StatusCode.UNAVAILABLE),
    (SigningError, grpc.StatusCode.INTERNAL),
)


def status_code_for(error: EsfError) -> grpc.StatusCode:
    for error_type, status_code in _STATUS_BY_ERROR:
        if isinstance(error, error_type):
            return status_code
    return grpc.StatusCode.INTERNAL


def abort_with_domain_error(context: grpc.ServicerContext, error: EsfError) -> None:
    context.abort(status_code_for(error), error.message)
