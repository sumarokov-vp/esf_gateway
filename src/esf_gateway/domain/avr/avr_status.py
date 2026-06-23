from enum import StrEnum


class AvrStatus(StrEnum):
    DRAFT = "DRAFT"
    SENT = "SENT"
    IN_PROCESSING = "IN_PROCESSING"
    DELIVERED = "DELIVERED"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    REVOKED = "REVOKED"
