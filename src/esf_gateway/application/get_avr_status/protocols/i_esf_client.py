from typing import Protocol


class EsfStatusReader(Protocol):
    def get_status(self, registration_number: str) -> str: ...
