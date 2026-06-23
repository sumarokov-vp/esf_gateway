import importlib


def test_package_imports() -> None:
    importlib.import_module("esf_gateway")


def test_domain_imports() -> None:
    importlib.import_module("esf_gateway.domain.avr.avr_document")
    importlib.import_module("esf_gateway.domain.avr.avr_item")
    importlib.import_module("esf_gateway.domain.avr.avr_status")
    importlib.import_module("esf_gateway.domain.avr.party")


def test_application_use_cases_import() -> None:
    importlib.import_module("esf_gateway.application.issue_avr.issue_avr")
    importlib.import_module("esf_gateway.application.get_avr_status.get_avr_status")
    importlib.import_module(
        "esf_gateway.application.change_avr_status.change_avr_status"
    )


def test_infrastructure_fakes_import() -> None:
    importlib.import_module("esf_gateway.infrastructure.mapping.stub_avr_xml_mapper")
    importlib.import_module("esf_gateway.infrastructure.mapping.avr_xml_mapper")
    importlib.import_module("esf_gateway.infrastructure.ncanode.fake_signer")
    importlib.import_module("esf_gateway.infrastructure.soap.fake_esf_client")


def test_config_imports() -> None:
    importlib.import_module("esf_gateway.config.settings")


def test_transport_servicer_imports_with_generated_proto() -> None:
    importlib.import_module("esf_gateway.transport.grpc.avr_servicer")
