from enum import StrEnum


class ComponentViewFullDownloadAccessType0(StrEnum):
    BROADCOM_TOKEN = "broadcom_token"
    OPEN = "open"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
