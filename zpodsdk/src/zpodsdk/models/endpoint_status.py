from enum import Enum


class EndpointStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DELETED = "DELETED"
    MAINTENANCE = "MAINTENANCE"

    def __str__(self) -> str:
        return str(self.value)
