from enum import StrEnum


class ZpodNetworkStatus(StrEnum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"
    MISSING = "MISSING"
    UNKNOWN = "UNKNOWN"

    def __str__(self) -> str:
        return str(self.value)
