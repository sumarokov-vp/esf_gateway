import grpc

from esf_gateway.application.change_avr_status.change_avr_status import ChangeAvrStatus
from esf_gateway.application.get_avr_status.get_avr_status import GetAvrStatus
from esf_gateway.application.issue_avr.issue_avr import IssueAvr
from esf_gateway.domain.errors.esf_error import EsfError
from esf_gateway.transport.grpc.error_mapping import abort_with_domain_error
from esf_gateway.transport.grpc.proto_mapping import (
    issue_result_to_response,
    request_to_avr_document,
)
from esf_gateway.v1 import avr_pb2, avr_pb2_grpc


class AvrServicer(avr_pb2_grpc.AvrServiceServicer):
    def __init__(
        self,
        issue: IssueAvr,
        get_status: GetAvrStatus,
        change: ChangeAvrStatus,
    ) -> None:
        self._issue = issue
        self._get_status = get_status
        self._change = change

    # Доменные исключения (EsfError) транслируются в gRPC-статусы реестром
    # error_mapping (задача 018). Неизвестные исключения НЕ перехватываются —
    # gRPC сам отдаёт UNKNOWN/INTERNAL. Это единственное место с try/except
    # (политика проекта: обработка ошибок — в transport/composition root).
    def IssueAvr(
        self, request: avr_pb2.IssueAvrRequest, context: grpc.ServicerContext
    ) -> avr_pb2.IssueAvrResponse:
        try:
            document = request_to_avr_document(request)
            result = self._issue.execute(document)
            return issue_result_to_response(result)
        except EsfError as error:
            abort_with_domain_error(context, error)
            raise

    def GetAvrStatus(
        self, request: avr_pb2.GetAvrStatusRequest, context: grpc.ServicerContext
    ) -> avr_pb2.GetAvrStatusResponse:
        try:
            status = self._get_status.execute(request.registration_number)
            return avr_pb2.GetAvrStatusResponse(status=status)
        except EsfError as error:
            abort_with_domain_error(context, error)
            raise

    def ChangeAvrStatus(
        self, request: avr_pb2.ChangeAvrStatusRequest, context: grpc.ServicerContext
    ) -> avr_pb2.ChangeAvrStatusResponse:
        try:
            status = self._change.execute(
                request.registration_number,
                request.target_status,
            )
            return avr_pb2.ChangeAvrStatusResponse(status=status)
        except EsfError as error:
            abort_with_domain_error(context, error)
            raise
