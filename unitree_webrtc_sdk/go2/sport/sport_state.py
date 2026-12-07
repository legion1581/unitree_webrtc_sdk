"""Current motion mode of a Go2, decoded from ``rt/sportmodestate``.

Which field carries the mode depends on the motion-control mode reported by
``MotionSwitcherClient.CheckMode()``:

* ``mcf`` (firmware 1.1.7 and later): ``mode`` stays 0 and ``error_code``
  holds a full mode code (:data:`MCF_MODE_CODES`, e.g. 2008 = FreeBound).
* ``normal`` / ``advanced`` / ``ai`` / ``ai-w`` (older firmware): the small
  ``mode`` enum (:data:`LEGACY_MODES`), refined by ``gait_type`` and the
  ``error_code`` flag bits.

Decoded names are the :class:`~unitree_webrtc_sdk.go2.sport.sport_client.SportClient`
method that enters the mode (``"FreeBound"``, ``"Pose"``, ``"Damp"``, ...).

Under mcf the plain gaits (StaticWalk, TrotRun,
EconomicGait) report BalanceStand (1013), and BalanceStand / idle frames do not
end the selected mode. :class:`SportModeTracker` therefore keeps the last real
mode for those frames; call :meth:`SportModeTracker.seed` after a successful
StaticWalk / TrotRun / EconomicGait / StandUp so the tracker knows which one
was chosen.
"""

import threading
from typing import Callable, Optional

from ...core.channel import ChannelSubscriber, resolve_connection
from ...core.connection import RobotConnection

SPORT_MODE_STATE_TOPIC = "rt/sportmodestate"

"""
" mcf: error_code -> mode
"""
MCF_MODE_CODES = {
    0: "Idle",
    100: "FreeWalk",
    1001: "Damp",
    1002: "StandUp",          # joint lock
    1004: "StandDown",
    1005: "Move",
    1006: "Hello",
    1007: "Sit",
    1013: "BalanceStand",
    1015: "StaticWalk",
    1016: "TrotRun",
    1017: "EconomicGait",
    1091: "Pose",
    2006: "StandDown",        # lowering, before the motors go passive
    2007: "FreeAvoid",
    2008: "FreeBound",
    2009: "FreeJump",
    2010: "ClassicWalk",      # "Walk Stair" in the app
    2011: "HandStand",
    2016: "CrossStep",
    2017: "WalkUpright",
    2019: "ForceFollow",      # "Leash" in the app
    2021: "RageMode",
}

# Modes the robot reports as BalanceStand under mcf; seed them on a successful call.
MCF_SEED_MODES = frozenset({"StandUp", "StaticWalk", "TrotRun", "EconomicGait"})

"""
" normal / advanced / ai / ai-w: mode enum
"""
LEGACY_MODES = {
    0: "Idle",
    1: "BalanceStand",
    2: "Pose",
    3: "Locomotion",
    5: "StandDown",
    6: "StandUp",
    7: "Damp",
    8: "RecoveryStand",
    9: "FreeWalk",
    10: "Sit",
    15: "FreeBound",
    16: "FreeJump",
    17: "FreeAvoid",
    18: "Stair",
    19: "Stand",
    20: "CrossStep",
}
LEGACY_GAITS = ("Idle", "Walk", "Run", "Stair", "DownStair", "Adjust")

# legacy error_code flag bits
LEGACY_FLAG_CONTINUOUS_GAIT = 1 << 0
LEGACY_FLAG_STAND_OUT = 1 << 1
LEGACY_FLAG_ECONOMIC_GAIT = 1 << 4
LEGACY_FLAG_LEAD_FOLLOW = 1 << 5


def _field(state, name, default=0):
    if isinstance(state, dict):
        return state.get(name, default) or default
    return getattr(state, name, default) or default


def decode_legacy_mode(state) -> str:
    """Mode under normal / advanced / ai / ai-w (``mode`` enum firmware)."""
    mode = _field(state, "mode")
    gait = _field(state, "gait_type")
    err = _field(state, "error_code")
    if not mode:
        return "BalanceStand"
    if err & LEGACY_FLAG_STAND_OUT:
        return "StandOut"
    if err & LEGACY_FLAG_ECONOMIC_GAIT:
        return "EconomicGait"
    if err & LEGACY_FLAG_LEAD_FOLLOW:
        return "ForceFollow"
    name = LEGACY_MODES.get(mode)
    if name in (None, "Idle"):
        return "BalanceStand"
    if name in ("Damp", "StandUp"):
        return name
    gait_name = LEGACY_GAITS[gait] if 0 <= gait < len(LEGACY_GAITS) else "Walk"
    continuous = bool(err & LEGACY_FLAG_CONTINUOUS_GAIT)
    if name == "Locomotion" or gait_name in ("Run", "Stair", "DownStair") or continuous:
        if gait_name in ("Walk", "Run"):
            return ("Continuous" if continuous else "") + gait_name
        return gait_name if gait_name in ("Stair", "DownStair") else "Walk"
    return name


def decode_mcf_code(error_code: int) -> Optional[str]:
    """Raw mcf mode for one frame (``None`` for an unknown code)."""
    return MCF_MODE_CODES.get(int(error_code or 0))


class SportModeTracker:
    """Turns ``rt/sportmodestate`` frames into the robot's current mode.

    Args:
        motion_mode: ``MotionSwitcherClient.CheckMode()`` name (``"mcf"`` on 1.1.15).
    """

    def __init__(self, motion_mode: str = "mcf"):
        self.motion_mode = motion_mode
        self._last = "FreeWalk"
        self.current: Optional[str] = None

    def seed(self, mode: str) -> None:
        """Record a mode entered by a successful command (see :data:`MCF_SEED_MODES`)."""
        self._last = mode
        if self.motion_mode == "mcf":
            self.current = mode

    def update(self, state) -> str:
        if self.motion_mode != "mcf":
            self.current = decode_legacy_mode(state)
            return self.current
        name = decode_mcf_code(_field(state, "error_code"))
        if name in ("Idle", "Hello") or not _field(state, "error_code"):
            self.current = "FreeWalk"
        elif name in (None, "BalanceStand"):
            self.current = self._last
        else:
            self._last = name
            self.current = name
        return self.current


class SportModeMonitor:
    """Live current mode of one robot.

    ::

        mon = SportModeMonitor()          # default connection, mcf
        mon.Start(lambda mode: print("now", mode))
        sport.FreeBound(True)             # -> "now FreeBound"
        print(mon.mode)

    The callback runs on the connection's event loop thread whenever the mode changes.
    """

    def __init__(self, connection: Optional[RobotConnection] = None, motion_mode: str = "mcf"):
        self._connection = connection
        self._tracker = SportModeTracker(motion_mode)
        self._sub: Optional[ChannelSubscriber] = None
        self._callback: Optional[Callable[[str], None]] = None
        self._lock = threading.Lock()
        self.state = None

    @property
    def mode(self) -> Optional[str]:
        return self._tracker.current

    @property
    def motion_mode(self) -> str:
        return self._tracker.motion_mode

    @motion_mode.setter
    def motion_mode(self, value: str):
        self._tracker.motion_mode = value

    def seed(self, mode: str) -> None:
        with self._lock:
            before = self._tracker.current
            self._tracker.seed(mode)
            changed = self._tracker.current != before
        if changed and self._callback:
            self._callback(self._tracker.current)

    def Start(self, callback: Optional[Callable[[str], None]] = None) -> "SportModeMonitor":
        self._callback = callback
        self._sub = ChannelSubscriber(SPORT_MODE_STATE_TOPIC, connection=resolve_connection(self._connection))
        self._sub.Init(self._on_state)
        return self

    def Stop(self) -> None:
        if self._sub is not None:
            self._sub.Close()
            self._sub = None

    def _on_state(self, msg) -> None:
        with self._lock:
            self.state = msg
            before = self._tracker.current
            now = self._tracker.update(msg)
        if now != before and self._callback:
            self._callback(now)

    def __enter__(self):
        return self.Start() if self._sub is None else self

    def __exit__(self, *exc):
        self.Stop()
