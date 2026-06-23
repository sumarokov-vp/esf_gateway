from esf_gateway.application.change_avr_status.change_avr_status import ChangeAvrStatus
from esf_gateway.application.get_avr_status.get_avr_status import GetAvrStatus
from esf_gateway.application.issue_avr.issue_avr import IssueAvr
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

    # Маппинг ошибок ИС ЭСФ → gRPC status (context.set_code/set_details)
    # реализуется в заблокированной задаче 018. Здесь исключения не перехватываются
    # (политика проекта: их обрабатывает вызывающий слой / composition root).
    def IssueAvr(self, request, context) -> avr_pb2.IssueAvrResponse:
        document = request_to_avr_document(request)
        result = self._issue.execute(document)
        return issue_result_to_response(result)

    def GetAvrStatus(self, request, context) -> avr_pb2.GetAvrStatusResponse:
        status = self._get_status.execute(request.registration_number)
        return avr_pb2.GetAvrStatusResponse(status=status)

    def ChangeAvrStatus(self, request, context) -> avr_pb2.ChangeAvrStatusResponse:
        status = self._change.execute(
            request.registration_number,
            request.target_status,
        )
        return avr_pb2.ChangeAvrStatusResponse(status=status)
