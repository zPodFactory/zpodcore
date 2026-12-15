from enum import StrEnum


class ZpodDiskKind(StrEnum):
    USER = "user"
    ZPOD = "zpod"

    def __str__(self) -> str:
        return str(self.value)
