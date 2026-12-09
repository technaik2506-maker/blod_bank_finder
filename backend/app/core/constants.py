from enum import Enum


class BloodGroup(str, Enum):
    """Supported ABO/Rh blood groups."""

    A_POS = "A+"
    A_NEG = "A-"
    B_POS = "B+"
    B_NEG = "B-"
    AB_POS = "AB+"
    AB_NEG = "AB-"
    O_POS = "O+"
    O_NEG = "O-"


ALL_BLOOD_GROUPS: tuple[BloodGroup, ...] = tuple(BloodGroup)

SUPPORTED_RADII_KM: tuple[int, ...] = (5, 10, 25)
DEFAULT_RADIUS_KM: int = 10

STALENESS_THRESHOLD_HOURS: int = 24
MAX_FUTURE_CLOCK_SKEW_SECONDS: int = 300

PUBLIC_DISCLAIMER: str = (
    "Blood availability is subject to change. Please contact the blood bank "
    "directly to confirm stock availability before travelling."
)
NATIONAL_EMERGENCY_NUMBER: str = "112"


class UserRole(str, Enum):
    """Application authentication roles (Seeker is unauthenticated)."""

    ADMIN = "admin"
    STAFF = "staff"
