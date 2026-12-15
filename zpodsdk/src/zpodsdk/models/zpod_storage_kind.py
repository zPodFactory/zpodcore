from enum import StrEnum


class ZpodStorageKind(StrEnum):
    USER = "user"
    ZCORE = "zcore"

    def __str__(self) -> str:
        return str(self.value)
