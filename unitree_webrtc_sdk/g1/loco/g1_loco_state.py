"""Current FSM state of a G1, from ``rt/sportmodestate``.

Each frame carries ``fsm_id`` (see :data:`~unitree_webrtc_sdk.g1.loco.g1_loco_api.G1_FSM_NAMES`),
``fsm_mode`` (0 standing still, 1 stepping), ``task_id`` and ``task_time``.
``SetFsmId`` answers 0 before the switch and a change the robot does not allow is
dropped without an error, so this topic is the way to see whether a switch happened.
"""

import threading
import time
from typing import Callable, Optional

from ...core.channel import ChannelSubscriber, resolve_connection
from ...core.connection import RobotConnection
from .g1_loco_api import G1_FSM_NAMES

LOCO_STATE_TOPIC = "rt/sportmodestate"


def fsm_name(fsm_id: int) -> str:
    """Name of an FSM id (``"FSM<id>"`` when unknown)."""
    return G1_FSM_NAMES.get(int(fsm_id), f"FSM{int(fsm_id)}")


class LocoStateMonitor:
    """Live FSM id of one robot.

    ::

        mon = LocoStateMonitor().Start(lambda fsm_id, name: print(fsm_id, name))
        loco.Start()                       # -> 501 (29-DoF) or 500
        print(mon.fsm_id, mon.name)
        mon.WaitFor({500, 501}, timeout=10)

    The callback runs on the connection's event loop thread whenever ``fsm_id`` changes.
    """

    _names = G1_FSM_NAMES

    def __init__(self, connection: Optional[RobotConnection] = None):
        self._connection = connection
        self._sub: Optional[ChannelSubscriber] = None
        self._callback: Optional[Callable[[int, str], None]] = None
        self._cond = threading.Condition()
        self.fsm_id: Optional[int] = None
        self.state = None
        self._last: Optional[float] = None

    @property
    def name(self) -> Optional[str]:
        return None if self.fsm_id is None else self._name(self.fsm_id)

    def _name(self, fsm_id: int) -> str:
        return self._names.get(int(fsm_id), f"FSM{int(fsm_id)}")

    @property
    def age(self) -> Optional[float]:
        """Seconds since the last frame (``None`` before the first one)."""
        return None if self._last is None else time.monotonic() - self._last

    def Start(self, callback: Optional[Callable[[int, str], None]] = None) -> "LocoStateMonitor":
        self._callback = callback
        self._sub = ChannelSubscriber(LOCO_STATE_TOPIC, connection=resolve_connection(self._connection))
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

    def _on_state(self, msg) -> None:
        fid = msg.get("fsm_id") if isinstance(msg, dict) else getattr(msg, "fsm_id", None)
        if fid is None:
            return
        fid = int(fid)
        with self._cond:
            self.state = msg
            self._last = time.monotonic()
            changed = fid != self.fsm_id
            self.fsm_id = fid
            self._cond.notify_all()
        if changed and self._callback:
            self._callback(fid, self._name(fid))

    def __enter__(self):
        return self.Start() if self._sub is None else self

    def __exit__(self, *exc):
        self.Stop()
