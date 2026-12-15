from enum import StrEnum


class ZpodNetworkRouting(StrEnum):
    GLOBAL = "GLOBAL"
    LOCAL = "LOCAL"
    PENDING = "PENDING"

    def __str__(self) -> str:
        return str(self.value)
