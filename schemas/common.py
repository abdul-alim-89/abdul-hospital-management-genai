from enum import IntEnum


class CacheTTL(IntEnum):
    SEC_30 = 30
    MIN_1 = 60
    MIN_2 = 120
    MIN_5 = 300
    MIN_10 = 600
    MIN_15 = 900
    MIN_30 = 1800
    HOUR_1 = 3600