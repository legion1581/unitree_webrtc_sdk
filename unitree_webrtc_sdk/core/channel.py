"""Topic publish/subscribe with the shape of ``unitree_sdk2py.core.channel``.

DDS code::

    ChannelFactoryInitialize(0, "eth0")
    sub = ChannelSubscriber("rt/lowstate", LowState_)
    sub.Init(handler, 10)

WebRTC code::

    ChannelFactoryInitialize(conn)            # or pass connection= explicitly
    sub = ChannelSubscriber("rt/lowstate")    # the IDL type is optional and unused
    sub.Init(handler, 10)

Messages are delivered as :class:`~unitree_webrtc_sdk.core.msg.Msg` (a dict
with attribute access), so ``msg.imu_state.rpy`` works as with the IDL types.
Handlers run on the connection's event-loop thread.

Only topics the robot's ``webrtc_bridge`` forwards are reachable; DDS names
that the bridge carries under another name (``rt/lowstate`` ->
``rt/lf/lowstate``) are translated, see :data:`TOPIC_ALIASES`.
"""

import logging
import queue
import threading
from typing import Any, Callable, Optional

from .connection import RobotConnection
from .msg import to_msg

logger = logging.getLogger(__name__)

# DDS topic name -> name the webrtc bridge forwards it under.
TOPIC_ALIASES = {
    "rt/lowstate": "rt/lf/lowstate",
    "rt/sportmodestate": "rt/lf/sportmodestate",
}

_default_connection: Optional[RobotConnection] = None


def ChannelFactoryInitialize(connection: RobotConnection, *_ignored) -> RobotConnection:
    """Set the default connection used by clients and channels created without one.

    Counterpart of the DDS ``ChannelFactoryInitialize(domain, interface)``.
    Multi-robot programs should pass ``connection=`` explicitly instead.
    """
    global _default_connection
    if not isinstance(connection, RobotConnection):
        raise TypeError("ChannelFactoryInitialize expects a RobotConnection")
    _default_connection = connection
    return connection


def default_connection() -> RobotConnection:
    if _default_connection is None:
        raise RuntimeError(
            "no connection: pass connection=... or call ChannelFactoryInitialize(conn) first"
        )
    return _default_connection


def resolve_connection(connection: Optional[RobotConnection]) -> RobotConnection:
    return connection if connection is not None else default_connection()


def webrtc_topic(name: str) -> str:
    return TOPIC_ALIASES.get(name, name)


class ChannelSubscriber:
    """Subscribe to a robot topic.

    Args:
        name: Topic name (``rt/...``).
        type: Accepted for DDS source compatibility; ignored.
        connection: Robot to subscribe on (default: ``ChannelFactoryInitialize``).
        raw: Deliver the full transport message (``{"type","topic","data"}``)
            instead of just ``data``.
    """

    def __init__(self, name: str, type: Any = None, connection: Optional[RobotConnection] = None,
                 raw: bool = False):
        self.__name = name
        self.__topic = webrtc_topic(name)
        self.__conn = resolve_connection(connection)
        self.__raw = raw
        self.__handler: Optional[Callable[[Any], None]] = None
        self.__queue: Optional[queue.Queue] = None
        self.__unsubscribe: Optional[Callable[[], None]] = None
        self.__lock = threading.Lock()

    @property
    def topic(self) -> str:
        return self.__topic

    def Init(self, handler: Optional[Callable[[Any], None]] = None, queueLen: int = 0):
        """Start receiving. With a ``handler`` messages are pushed to it; without
        one they are queued (``queueLen`` items, 0 = 1) for :meth:`Read`."""
        with self.__lock:
            if self.__unsubscribe is not None:
                return
            self.__handler = handler
            if handler is None:
                self.__queue = queue.Queue(maxsize=max(1, queueLen))
            self.__unsubscribe = self.__conn.subscribe(self.__topic, self.__on_message)

    def Read(self, timeout: Optional[float] = None) -> Any:
        """Return the next message (queue mode), or None on timeout."""
        if self.__queue is None:
            raise RuntimeError("Read() needs Init() without a handler")
        try:
            return self.__queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def Close(self):
        with self.__lock:
            if self.__unsubscribe is not None:
                self.__unsubscribe()
                self.__unsubscribe = None

    def __on_message(self, message: dict):
        payload = message if self.__raw else message.get("data")
        msg = to_msg(payload)
        if self.__handler is not None:
            self.__handler(msg)
            return
        q = self.__queue
        while True:
            try:
                q.put_nowait(msg)
                return
            except queue.Full:  # keep the newest, like a DDS KEEP_LAST reader
                try:
                    q.get_nowait()
                except queue.Empty:
                    pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.Close()


class ChannelPublisher:
    """Publish on a robot topic (only topics the bridge accepts from clients)."""

    def __init__(self, name: str, type: Any = None, connection: Optional[RobotConnection] = None):
        self.__topic = webrtc_topic(name)
        self.__conn = resolve_connection(connection)

    @property
    def topic(self) -> str:
        return self.__topic

    def Init(self):
        pass

    def Write(self, msg: Any, timeout: Optional[float] = None) -> bool:
        """Send ``msg`` (dict / Msg / dataclass) as JSON. Returns True when queued."""
        if hasattr(msg, "__dataclass_fields__"):
            from dataclasses import asdict
            msg = asdict(msg)
        self.__conn.publish(self.__topic, msg)
        return True

    def Close(self):
        pass
