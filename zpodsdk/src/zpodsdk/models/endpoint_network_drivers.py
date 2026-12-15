from enum import StrEnum


class EndpointNetworkDrivers(StrEnum):
    NSXT = "nsxt"
    NSXT_PROJECTS = "nsxt_projects"

    def __str__(self) -> str:
        return str(self.value)
