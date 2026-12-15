from enum import StrEnum


class ZpodDiskStatus(StrEnum):
    ACTIVE = "ACTIVE"
    MISSING = "MISSING"
    PENDING = "PENDING"
    UNKNOWN = "UNKNOWN"

    def __str__(self) -> str:
        return str(self.value)
