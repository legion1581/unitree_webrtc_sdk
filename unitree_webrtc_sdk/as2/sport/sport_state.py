"""Current FSM state of an As2, from ``rt/sportmodestate``.

Each frame carries ``mode`` (the FSM id, see :data:`~unitree_webrtc_sdk.as2.sport.sport_api.AS2_FSM_NAMES`),
``progress`` (1 while a transition or gesture runs), ``position`` (odometry),
``velocity`` and ``imu_state``.
"""

import threading
import time
from typing import Callable, Optional

from ...core.channel import ChannelSubscriber, resolve_connection
from ...core.connection import RobotConnection
from .sport_api import AS2_FSM_NAMES

SPORT_STATE_TOPIC = "rt/sportmodestate"


def fsm_name(fsm_id: int) -> str:
    """Name of an FSM id (``"FSM<id>"`` when unknown)."""
    return AS2_FSM_NAMES.get(int(fsm_id), f"FSM{int(fsm_id)}")


def _get(msg, name):
    return msg.get(name) if isinstance(msg, dict) else getattr(msg, name, None)


class SportStateMonitor:
    """Live FSM id of one robot.

    ::

        mon = SportStateMonitor().Start(lambda fsm_id, name: print(fsm_id, name))
        sport.HandStand(True)              # -> 8 HANDSTAND
        mon.WaitFor(AS2_FSM_HANDSTAND, timeout=5)
        print(mon.fsm_id, mon.name, mon.progress, mon.position)

    The callback runs on the connection's event loop thread whenever the FSM id changes.
    """

    def __init__(self, connection: Optional[RobotConnection] = None):
        self._connection = connection
        self._sub: Optional[ChannelSubscriber] = None
        self._callback: Optional[Callable[[int, str], None]] = None
        self._cond = threading.Condition()
        self.fsm_id: Optional[int] = None
        self.progress: Optional[float] = None
        self.state = None
        self._last: Optional[float] = None

    @property
    def name(self) -> Optional[str]:
        return None if self.fsm_id is None else fsm_name(self.fsm_id)

    @property
    def position(self):
        """Odometry ``[x, y, z]`` (m) of the last frame."""
        return None if self.state is None else list(_get(self.state, "position") or [])

    @property
    def age(self) -> Optional[float]:
        """Seconds since the last frame (``None`` before the first one)."""
        return None if self._last is None else time.monotonic() - self._last

    def Start(self, callback: Optional[Callable[[int, str], None]] = None) -> "SportStateMonitor":
        self._callback = callback
        self._sub = ChannelSubscriber(SPORT_STATE_TOPIC, connection=resolve_connection(self._connection))
        self._sub.Init(self._on_state)
        return self

    def Stop(self) -> None:
        if self._sub is not None:
            self._sub.Close()
            self._sub = None

    def WaitFor(self, fsm_id, timeout: float = 10.0) -> bool:
        """Block until the robot reports ``fsm_id`` (an int or a collection of ids)."""
        wanted = {int(fsm_id)} if isinstance(fsm_id, int) else {int(i) for i in fsm_id}
        with self._cond:
            return self._cond.wait_for(lambda: self.fsm_id in wanted, timeout)

    def WaitIdle(self, timeout: float = 10.0) -> bool:
        """Block until no transition or gesture is running (``progress`` 0)."""
        with self._cond:
            return self._cond.wait_for(lambda: self.progress == 0, timeout)

    def _on_state(self, msg) -> None:
        mode = _get(msg, "mode")
        if mode is None:
            return
        fid = int(mode)
        with self._cond:
            self.state = msg
            self.progress = _get(msg, "progress")
            self._last = time.monotonic()
            changed = fid != self.fsm_id
            self.fsm_id = fid
            self._cond.notify_all()
        if changed and self._callback:
            self._callback(fid, fsm_name(fid))

    def __enter__(self):
        return self.Start() if self._sub is None else self

    def __exit__(self, *exc):
        self.Stop()
