from enum import StrEnum


class ZpodPermission(StrEnum):
    ADMIN = "ADMIN"
    OWNER = "OWNER"
    USER = "USER"

    def __str__(self) -> str:
        return str(self.value)
