from typing import Protocol


class AvrSigner(Protocol):
    def sign(self, xml: str) -> str: ...
