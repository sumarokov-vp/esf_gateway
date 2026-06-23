from concurrent import futures

import grpc
from grpc_health.v1 import health, health_pb2, health_pb2_grpc

from esf_gateway.transport.grpc.avr_servicer import AvrServicer
from esf_gateway.v1 import avr_pb2_grpc

_AVR_SERVICE_NAME = "esf_gateway.v1.AvrService"


def build_server(
    servicer: AvrServicer, host: str, port: int, max_workers: int
) -> grpc.Server:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=max_workers))
    avr_pb2_grpc.add_AvrServiceServicer_to_server(servicer, server)

    health_servicer = health.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)
    health_servicer.set(_AVR_SERVICE_NAME, health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port(f"{host}:{port}")
    return server
