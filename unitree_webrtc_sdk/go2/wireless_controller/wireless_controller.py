"""Virtual remote: publish ``rt/wirelesscontroller`` like the app's on-screen joystick.

The DDS equivalent is ``ChannelPublisher("rt/wirelesscontroller", WirelessController_)``.
Sticks are -1..1 (``lx``/``ly`` left stick, ``rx``/``ry`` right stick); ``keys``
is the button bit mask (``KEY_*``). Publish continuously (the app sends ~20-50 Hz);
the robot treats a silent controller as released.
"""

import threading
import time
from typing import Optional

from ...core.channel import resolve_connection
from ...core.connection import RobotConnection

WIRELESS_CONTROLLER_TOPIC = "rt/wirelesscontroller"

# unitree_go::msg::WirelessController_ keys bit layout (xKeySwitchUnion)
KEY_R1 = 1 << 0
KEY_L1 = 1 << 1
KEY_START = 1 << 2
KEY_SELECT = 1 << 3
KEY_R2 = 1 << 4
KEY_L2 = 1 << 5
KEY_F1 = 1 << 6
KEY_F2 = 1 << 7
KEY_A = 1 << 8
KEY_B = 1 << 9
KEY_X = 1 << 10
KEY_Y = 1 << 11
KEY_UP = 1 << 12
KEY_RIGHT = 1 << 13
KEY_DOWN = 1 << 14
KEY_LEFT = 1 << 15


class WirelessController:
    """Send joystick state, once (:meth:`Write`) or continuously (:meth:`Start`)."""

    def __init__(self, connection: Optional[RobotConnection] = None, rate_hz: float = 20.0):
        self.__conn = resolve_connection(connection)
        self.__period = 1.0 / rate_hz
        self.__state = {"lx": 0.0, "ly": 0.0, "rx": 0.0, "ry": 0.0, "keys": 0}
        self.__lock = threading.Lock()
        self.__thread: Optional[threading.Thread] = None
        self.__stop = threading.Event()

    def Write(self, lx: float = 0.0, ly: float = 0.0, rx: float = 0.0, ry: float = 0.0, keys: int = 0) -> None:
        """Publish one sample."""
        self.__conn.publish(WIRELESS_CONTROLLER_TOPIC, _sample(lx, ly, rx, ry, keys))

    def Set(self, lx: float = 0.0, ly: float = 0.0, rx: float = 0.0, ry: float = 0.0, keys: int = 0) -> None:
        """Update the state sent by the background loop."""
        with self.__lock:
            self.__state = _sample(lx, ly, rx, ry, keys)

    def Start(self) -> None:
        """Publish the current state at ``rate_hz`` from a background thread."""
        if self.__thread is not None:
            return
        self.__stop.clear()
        self.__thread = threading.Thread(target=self.__run, name="wireless-controller", daemon=True)
        self.__thread.start()

    def Stop(self) -> None:
        """Release the sticks (send neutral) and stop the loop."""
        self.__stop.set()
        if self.__thread is not None:
            self.__thread.join()
            self.__thread = None
        self.Set()
        if self.__conn.is_connected:
            self.Write()

    def __run(self):
        while not self.__stop.is_set():
            with self.__lock:
                state = dict(self.__state)
            try:
                self.__conn.publish(WIRELESS_CONTROLLER_TOPIC, state)
            except Exception:
                pass
            time.sleep(self.__period)

    def __enter__(self):
        self.Start()
        return self

    def __exit__(self, *exc):
        self.Stop()


def _clip(v: float) -> float:
    return max(-1.0, min(1.0, float(v)))


def _sample(lx, ly, rx, ry, keys) -> dict:
    return {"lx": _clip(lx), "ly": _clip(ly), "rx": _clip(rx), "ry": _clip(ry), "keys": int(keys)}
