from enum import Enum


class ComponentViewFullDownloadAccessType0(str, Enum):
    BROADCOM_TOKEN = "broadcom_token"
    OPEN = "open"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
