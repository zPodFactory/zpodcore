from enum import StrEnum


class ZpodNetworkKind(StrEnum):
    USER = "user"
    ZCORE = "zcore"
    ZPOD = "zpod"

    def __str__(self) -> str:
        return str(self.value)
