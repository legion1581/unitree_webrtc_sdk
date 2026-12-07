from enum import Enum


class RobotType(str, Enum):
    """Robot models the SDK knows about."""

    GO2 = "Go2"
    G1 = "G1"
    R1 = "R1"
    H2 = "H2"
    AS2 = "As2"

    @classmethod
    def parse(cls, value) -> "RobotType":
        if isinstance(value, cls):
            return value
        key = str(value).strip().lower()
        for member in cls:
            if member.value.lower() == key or member.name.lower() == key:
                return member
        raise ValueError(f"unknown robot type {value!r}; expected one of {[m.value for m in cls]}")

    @property
    def device_type(self) -> str:
        """Name passed to unitree_webrtc_connect (cloud app headers, multicast group)."""
        # The transport only knows Go2 / G1 / R1. H2 and As2 are mapped to the
        # Explorer-line (G1) cloud + multicast groups; NOT yet verified on them.
        return {RobotType.GO2: "Go2", RobotType.R1: "R1"}.get(self, "G1")

    def __str__(self) -> str:
        return self.value
