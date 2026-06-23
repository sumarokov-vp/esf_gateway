import signal
import threading
from types import FrameType

import httpx

from esf_gateway.application.change_avr_status.change_avr_status import ChangeAvrStatus
from esf_gateway.application.get_avr_status.get_avr_status import GetAvrStatus
from esf_gateway.application.issue_avr.issue_avr import IssueAvr
from esf_gateway.application.issue_avr.protocols.i_avr_signer import AvrSigner
from esf_gateway.application.issue_avr.protocols.i_esf_client import EsfClient
from esf_gateway.config.settings import Settings
from esf_gateway.infrastructure.mapping.avr_xml_mapper import AvrXmlMapper
from esf_gateway.infrastructure.ncanode.fake_signer import FakeSigner
from esf_gateway.infrastructure.ncanode.ncanode_signer import NcanodeSigner
from esf_gateway.infrastructure.soap.esf_soap_client import EsfSoapClient
from esf_gateway.infrastructure.soap.fake_esf_client import FakeEsfClient
from esf_gateway.transport.grpc.avr_servicer import AvrServicer
from esf_gateway.transport.grpc.server import build_server

_SHUTDOWN_GRACE_SECONDS = 10


def main() -> None:
    settings = Settings()

    http_client: httpx.Client | None
    signer: AvrSigner
    esf: EsfClient
    soap_client: EsfSoapClient | None = None
    if settings.esf_use_fakes:
        http_client = None
        signer = FakeSigner()
        esf = FakeEsfClient()
    else:
        http_client = httpx.Client(timeout=settings.ncanode_timeout_seconds)
        signer = NcanodeSigner(
            settings.ncanode_base_url,
            settings.ncanode_timeout_seconds,
            http_client,
            settings.ncanode_key_b64,
            settings.ncanode_key_password,
        )
        wsdl_url = settings.esf_wsdl_url or ""
        session_wsdl_url = settings.esf_session_wsdl_url or ""
        soap_client = EsfSoapClient(
            wsdl_url,
            session_wsdl_url,
            settings.esf_timeout_seconds,
            settings.esf_tin,
            settings.esf_x509_certificate,
            settings.esf_signature_type,
            settings.esf_sender_signer_name,
            settings.esf_auto_calculating,
        )
        esf = soap_client

    mapper = AvrXmlMapper()
    issue = IssueAvr(mapper, signer, esf)
    get_status = GetAvrStatus(esf)
    change = ChangeAvrStatus(esf)
    servicer = AvrServicer(issue, get_status, change)

    server = build_server(
        servicer,
        settings.grpc_host,
        settings.grpc_port,
        settings.grpc_max_workers,
    )

    shutdown_requested = threading.Event()

    def _request_shutdown(signum: int, frame: FrameType | None) -> None:
        shutdown_requested.set()

    signal.signal(signal.SIGTERM, _request_shutdown)
    signal.signal(signal.SIGINT, _request_shutdown)

    server.start()
    try:
        shutdown_requested.wait()
        server.stop(_SHUTDOWN_GRACE_SECONDS).wait()
    finally:
        if soap_client is not None:
            soap_client.close()
        if http_client is not None:
            http_client.close()


if __name__ == "__main__":
    main()
