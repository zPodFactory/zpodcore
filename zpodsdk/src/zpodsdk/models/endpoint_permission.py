from enum import StrEnum


class EndpointPermission(StrEnum):
    USER = "USER"

    def __str__(self) -> str:
        return str(self.value)
