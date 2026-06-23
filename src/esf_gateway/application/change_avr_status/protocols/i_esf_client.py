from typing import Protocol


class EsfStatusChanger(Protocol):
    def change_status(self, registration_number: str, target_status: str) -> str: ...
