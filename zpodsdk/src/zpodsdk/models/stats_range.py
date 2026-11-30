from enum import Enum


class StatsRange(str, Enum):
    ALL = "all"
    VALUE_0 = "24h"
    VALUE_1 = "7d"
    VALUE_2 = "30d"
    VALUE_3 = "90d"
    VALUE_4 = "12m"

    def __str__(self) -> str:
        return str(self.value)
