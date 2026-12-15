from enum import StrEnum


class EndpointStatus(StrEnum):
    ACTIVE = "ACTIVE"
    DELETED = "DELETED"
    MAINTENANCE = "MAINTENANCE"

    def __str__(self) -> str:
        return str(self.value)
