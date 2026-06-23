"""Кодогенерация Python-кода из .proto-файлов через grpcio-tools.

Запуск:
    uv run python scripts/gen_proto.py
"""
import sys
from pathlib import Path

# Корень проекта — родитель директории scripts/
ROOT = Path(__file__).resolve().parent.parent

PROTO_PATH = ROOT / "proto"
OUT_PATH = ROOT / "src"
PROTO_FILE = "proto/esf_gateway/v1/avr.proto"


def main() -> None:
    from grpc_tools import protoc  # type: ignore[import-untyped]

    args = [
        "grpc_tools.protoc",
        f"--proto_path={PROTO_PATH}",
        f"--python_out={OUT_PATH}",
        f"--pyi_out={OUT_PATH}",
        f"--grpc_python_out={OUT_PATH}",
        str(PROTO_PATH / "esf_gateway" / "v1" / "avr.proto"),
    ]

    print(f"[gen_proto] Запуск protoc из {ROOT}")
    print(f"[gen_proto] proto_path = {PROTO_PATH}")
    print(f"[gen_proto] out = {OUT_PATH}")

    ret = protoc.main(args)
    if ret != 0:
        print(f"[gen_proto] ОШИБКА: protoc завершился с кодом {ret}", file=sys.stderr)
        sys.exit(ret)

    # Сгенерированный grpc-код использует grpc.experimental (динамический атрибут),
    # на котором pyright даёт ложные reportAttributeAccessIssue. Файлы не редактируются
    # вручную и лежат в .gitignore — подавляем проверку типов прямо в них, не трогая
    # настройки pyright в pyproject (см. todo 019).
    type_ignore_header = "# type: ignore\n"
    for grpc_file in sorted((OUT_PATH / "esf_gateway" / "v1").glob("*_pb2_grpc.py")):
        content = grpc_file.read_text(encoding="utf-8")
        if not content.startswith(type_ignore_header):
            grpc_file.write_text(type_ignore_header + content, encoding="utf-8")

    print("[gen_proto] Успешно. Сгенерированные файлы:")
    for f in sorted((OUT_PATH / "esf_gateway" / "v1").glob("*_pb2*")):
        print(f"  {f.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
