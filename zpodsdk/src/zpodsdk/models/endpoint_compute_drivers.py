from enum import StrEnum


class EndpointComputeDrivers(StrEnum):
    VSPHERE = "vsphere"

    def __str__(self) -> str:
        return str(self.value)
