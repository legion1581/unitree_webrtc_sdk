"""One WebRTC session to one robot.

:class:`RobotConnection` wraps ``unitree_webrtc_connect.UnitreeWebRTCConnection``
and is the object every client and channel is bound to. Open as many as you
have robots; each one is independent.

Blocking use (the connection runs on a shared background loop)::

    conn = RobotConnection("192.168.123.161", aes_key="...")
    conn.connect()
    ...
    conn.close()

asyncio use (the connection runs on the caller's loop)::

    async with RobotConnection("192.168.123.161", aes_key="...") as conn:
        ...
"""

import asyncio
import itertools
import logging
import os
import random
import threading
from typing import Any, Callable, Dict, List, Optional

from unitree_webrtc_connect import (
    DATA_CHANNEL_TYPE,
    UnitreeWebRTCConnection,
    WebRTCConnectionMethod,
)

from . import _compat, runtime
from .robot_type import RobotType

_compat.apply()

logger = logging.getLogger(__name__)

Callback = Callable[[dict], None]

_ENV_PREFIX = "UNITREE_"


class ConnectionError(RuntimeError):  # noqa: A001 - mirrors the builtin on purpose
    """Raised when a call needs an open connection and there is none."""


class RobotConnection:
    """A WebRTC session to one robot.

    Args:
        ip: Robot IP (LocalSTA). Optional when ``serial_number`` is given:
            the robot is then found by multicast discovery.
        serial_number: Robot serial number. Required for Remote, used for
            discovery and as the default ``name``.
        method: ``"LocalSTA"`` (default), ``"LocalAP"`` or ``"Remote"``, or a
            ``WebRTCConnectionMethod``.
        aes_key: Per-robot 128-bit key as 32 hex chars. Required by Go2
            firmware >= 1.1.15, G1 >= 1.5.1 and every R1 for the LAN flow.
        username, password: Unitree account, needed for Remote only.
        region: ``"global"`` or ``"cn"`` cloud (Remote only).
        robot: Robot model, a :class:`RobotType` or its name.
        name: Free-form label used in logs; defaults to the serial number or IP.
        connect_timeout: Seconds to wait for the data channel to validate.
        request_timeout: Default RPC timeout in seconds for clients bound to
            this connection (each client can override with ``SetTimeout``).
    """

    def __init__(
        self,
        ip: Optional[str] = None,
        serial_number: Optional[str] = None,
        *,
        method: Any = None,
        aes_key: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        region: str = "global",
        robot: Any = RobotType.GO2,
        name: Optional[str] = None,
        connect_timeout: float = 15.0,
        request_timeout: float = 5.0,
    ):
        self.ip = ip
        self.serial_number = serial_number
        self.method = _parse_method(method)
        self.aes_key = aes_key
        self.username = username
        self.password = password
        self.region = region
        self.robot = RobotType.parse(robot)
        self.name = name or serial_number or ip or "robot"
        self.connect_timeout = connect_timeout
        self.request_timeout = request_timeout

        self._raw: Optional[UnitreeWebRTCConnection] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._ids = itertools.count(random.randint(1, 1 << 20))
        self._subs: Dict[str, List[Callback]] = {}
        self._subs_lock = threading.Lock()
        self._error_callbacks: List[Callback] = []
        self._errors: Dict[tuple, list] = {}
        self._frame_listeners: Dict[str, List[Callable[[Any], None]]] = {"video": [], "audio": []}

        if self.method is WebRTCConnectionMethod.LocalSTA and not (ip or serial_number):
            raise ValueError("LocalSTA needs an ip or a serial_number")
        if self.method is WebRTCConnectionMethod.Remote and not (serial_number and username and password):
            raise ValueError("Remote needs serial_number, username and password")

    # ------------------------------------------------------------------ config

    @classmethod
    def from_env(cls, **overrides) -> "RobotConnection":
        """Build a connection from ``UNITREE_*`` environment variables.

        ``UNITREE_ROBOT_IP``, ``UNITREE_SERIAL_NUMBER``, ``UNITREE_CONNECTION_METHOD``,
        ``UNITREE_AES_KEY`` (or ``UNITREE_AES_128_KEY``), ``UNITREE_USERNAME``, ``UNITREE_PASSWORD``,
        ``UNITREE_REGION``, ``UNITREE_ROBOT`` (model). Keyword arguments win.
        """
        env = os.environ.get
        kw = dict(
            ip=env(_ENV_PREFIX + "ROBOT_IP"),
            serial_number=env(_ENV_PREFIX + "SERIAL_NUMBER"),
            method=env(_ENV_PREFIX + "CONNECTION_METHOD"),
            aes_key=env(_ENV_PREFIX + "AES_KEY") or env(_ENV_PREFIX + "AES_128_KEY"),
            username=env(_ENV_PREFIX + "USERNAME"),
            password=env(_ENV_PREFIX + "PASSWORD"),
            region=env(_ENV_PREFIX + "REGION", "global"),
            robot=env(_ENV_PREFIX + "ROBOT", "Go2"),
        )
        kw.update({k: v for k, v in overrides.items() if v is not None})
        return cls(**kw)

    def __repr__(self) -> str:
        state = "connected" if self.is_connected else "closed"
        return f"<RobotConnection {self.robot.value} {self.name} {state}>"

    # -------------------------------------------------------------- lifecycle

    @property
    def is_connected(self) -> bool:
        dc = self.datachannel
        return bool(dc is not None and dc.data_channel_opened)

    @property
    def loop(self) -> asyncio.AbstractEventLoop:
        if self._loop is None:
            raise ConnectionError(f"{self.name}: not connected")
        return self._loop

    @property
    def raw(self) -> Optional[UnitreeWebRTCConnection]:
        """The underlying ``UnitreeWebRTCConnection`` (video/audio tracks, lidar decoder...)."""
        return self._raw

    @property
    def datachannel(self):
        return getattr(self._raw, "datachannel", None) if self._raw else None

    def connect(self) -> "RobotConnection":
        """Connect, blocking, on the shared background loop."""
        if self._loop is not None and runtime.current_loop() is self._loop:
            raise RuntimeError("use 'await connect_async()' on the connection's own loop")
        loop = self._loop or runtime.background_loop()
        runtime.call_blocking(loop, self._connect(loop))
        return self

    async def connect_async(self) -> "RobotConnection":
        """Connect from a running asyncio loop; the connection lives on that loop."""
        loop = self._loop or asyncio.get_running_loop()
        await runtime.run_on(loop, self._connect(loop))
        return self

    async def _connect(self, loop: asyncio.AbstractEventLoop) -> None:
        if self.is_connected:
            return
        self._loop = loop
        self._raw = UnitreeWebRTCConnection(
            self.method,
            serialNumber=self.serial_number,
            ip=self.ip,
            username=self.username,
            password=self.password,
            aes_128_key=self.aes_key,
            region=self.region,
            device_type=self.robot.device_type,
        )
        self._raw._sdk_message_hook = self._on_raw_message
        self._raw._sdk_video_track_callback = self._consume_video_track
        self._raw._sdk_audio_frame_callback = self._on_audio_frame
        logger.info("%s: connecting (%s)", self.name, self.method.name)
        await self._raw.connect()
        await self._raw.datachannel.wait_datachannel_open(self.connect_timeout)
        if self._raw.ip:
            self.ip = self._raw.ip
        with self._subs_lock:
            topics = list(self._subs)
        for topic in topics:
            self._raw.datachannel.pub_sub.subscribe(topic, self._make_dispatch(topic))
        logger.info("%s: connected", self.name)

    def close(self) -> None:
        """Close the session, blocking."""
        if self._loop is None or self._raw is None:
            return
        if runtime.current_loop() is self._loop:
            raise RuntimeError("use 'await close_async()' on the connection's own loop")
        runtime.call_blocking(self._loop, self._close())

    async def close_async(self) -> None:
        if self._loop is None or self._raw is None:
            return
        await runtime.run_on(self._loop, self._close())

    async def _close(self) -> None:
        raw, self._raw = self._raw, None
        if raw is not None:
            await raw.disconnect()
        logger.info("%s: closed", self.name)

    def reconnect(self) -> "RobotConnection":
        self.close()
        return self.connect()

    async def reconnect_async(self) -> "RobotConnection":
        await self.close_async()
        return await self.connect_async()

    def __enter__(self):
        return self.connect()

    def __exit__(self, *exc):
        self.close()

    async def __aenter__(self):
        return await self.connect_async()

    async def __aexit__(self, *exc):
        await self.close_async()

    # --------------------------------------------------------------- transport

    def next_request_id(self) -> int:
        return next(self._ids) & 0x7FFFFFFF

    def _require_dc(self):
        dc = self.datachannel
        if dc is None or not dc.data_channel_opened:
            raise ConnectionError(f"{self.name}: data channel is not open")
        return dc

    async def request(self, topic: str, payload: dict, timeout: Optional[float] = None) -> dict:
        """Send a ``req`` message and await the matching response message.

        Callable from any loop or thread-backed coroutine. Raises
        ``asyncio.TimeoutError`` when no response arrives in time.
        """
        timeout = self.request_timeout if timeout is None else timeout
        return await runtime.run_on(self.loop, self._request(topic, payload, timeout))

    async def _request(self, topic: str, payload: dict, timeout: float) -> dict:
        pub_sub = self._require_dc().pub_sub
        key = payload.get("header", {}).get("identity", {}).get("id")
        try:
            return await asyncio.wait_for(
                pub_sub.publish(topic, payload, DATA_CHANNEL_TYPE["REQUEST"]), timeout
            )
        except asyncio.TimeoutError:
            # drop the orphaned future so a late reply doesn't hit a cancelled one
            if key is not None:
                pub_sub.future_resolver.pending_callbacks.pop(key, None)
            raise

    def publish(self, topic: str, data: Any = None, msg_type: Optional[str] = None) -> None:
        """Fire-and-forget publish on ``topic`` (thread-safe)."""
        pub_sub = self._require_dc().pub_sub
        runtime.call_soon(self.loop, pub_sub.publish_without_callback, topic, data,
                          msg_type or DATA_CHANNEL_TYPE["MSG"])

    def publish_request_noreply(self, topic: str, payload: dict) -> None:
        self.publish(topic, payload, DATA_CHANNEL_TYPE["REQUEST"])

    # ----------------------------------------------------------- subscriptions

    def subscribe(self, topic: str, callback: Callback) -> Callable[[], None]:
        """Register ``callback(message)`` for ``topic``; returns an unsubscribe function.

        Several callbacks may share a topic: the robot is subscribed once and
        messages are fanned out. Callbacks run on the connection's loop thread
        and receive the raw transport message (``{"type", "topic", "data"}``).
        Subscriptions survive :meth:`reconnect`.
        """
        with self._subs_lock:
            first = topic not in self._subs
            self._subs.setdefault(topic, []).append(callback)
        if first and self.is_connected:
            pub_sub = self.datachannel.pub_sub
            runtime.call_soon(self.loop, pub_sub.subscribe, topic, self._make_dispatch(topic))

        def unsubscribe():
            self._unsubscribe(topic, callback)

        return unsubscribe

    def _unsubscribe(self, topic: str, callback: Callback) -> None:
        with self._subs_lock:
            cbs = self._subs.get(topic)
            if not cbs or callback not in cbs:
                return
            cbs.remove(callback)
            last = not cbs
            if last:
                del self._subs[topic]
        if last and self.is_connected:
            pub_sub = self.datachannel.pub_sub
            pub_sub.subscriptions.pop(topic, None)
            runtime.call_soon(self.loop, pub_sub.unsubscribe, topic)

    def _make_dispatch(self, topic: str) -> Callback:
        def dispatch(message: dict) -> None:
            with self._subs_lock:
                cbs = list(self._subs.get(topic, ()))
            for cb in cbs:
                try:
                    cb(message)
                except Exception:
                    logger.exception("%s: subscriber callback for %s failed", self.name, topic)

        return dispatch

    # ------------------------------------------------------------------ media

    def add_frame_listener(self, kind: str, callback: Callable[[Any], None]) -> Callable[[], None]:
        """Receive decoded media frames: ``kind`` is ``"video"`` (``av.VideoFrame``)
        or ``"audio"`` (``av.AudioFrame``). Runs on the connection's loop thread.
        Frames only flow while the channel is switched on (:meth:`set_media_channel`)."""
        listeners = self._frame_listeners[kind]
        listeners.append(callback)
        return lambda: listeners.remove(callback) if callback in listeners else None

    def set_media_channel(self, kind: str, on: bool) -> None:
        """Ask the robot to start/stop sending ``"video"`` or ``"audio"``."""
        msg_type = DATA_CHANNEL_TYPE["VID"] if kind == "video" else DATA_CHANNEL_TYPE["AUD"]
        self.publish("", "on" if on else "off", msg_type)

    async def _consume_video_track(self, track) -> None:
        from aiortc.mediastreams import MediaStreamError
        try:
            while True:
                frame = await track.recv()
                self._emit_frame("video", frame)
        except MediaStreamError:   # track ended (disconnect)
            return

    async def _on_audio_frame(self, frame) -> None:
        self._emit_frame("audio", frame)

    def _emit_frame(self, kind: str, frame) -> None:
        for cb in list(self._frame_listeners[kind]):
            try:
                cb(frame)
            except Exception:
                logger.exception("%s: %s frame listener failed", self.name, kind)

    def add_track(self, track) -> None:
        """Send a local aiortc ``MediaStreamTrack`` (audio) to the robot speaker."""
        pc = self._raw.pc if self._raw else None
        if pc is None:
            raise ConnectionError(f"{self.name}: not connected")
        runtime.call_soon(self.loop, pc.addTrack, track)

    async def set_traffic_saving(self, on: bool) -> bool:
        """Traffic saving must be OFF for high-rate topics such as the lidar voxel map."""
        pub_sub = self._require_dc().pub_sub
        data = {"req_type": "disable_traffic_saving", "instruction": "off" if on else "on"}
        reply = await runtime.run_on(self.loop, asyncio.wait_for(
            pub_sub.publish("", data, DATA_CHANNEL_TYPE["RTC_INNER_REQ"]), self.request_timeout))
        return (reply or {}).get("info", {}).get("execution") == "ok"

    # ----------------------------------------------------------- robot errors

    def on_error(self, callback: Callback) -> Callable[[], None]:
        """Register ``callback(event)`` for robot error reports.

        ``event`` is ``{"type": "errors"|"add_error"|"rm_error", "errors": [[ts, source, code], ...]}``.
        """
        self._error_callbacks.append(callback)
        return lambda: self._error_callbacks.remove(callback) if callback in self._error_callbacks else None

    @property
    def active_errors(self) -> List[list]:
        """Errors currently reported active by the robot, as ``[ts, source, code]``."""
        return list(self._errors.values())

    def _on_raw_message(self, msg: dict) -> bool:
        msg_type = msg.get("type")
        if msg_type not in _compat.ERROR_MSG_TYPES:
            return False
        data = msg.get("data") or []
        if data and not isinstance(data[0], (list, tuple)):
            data = [data]
        if msg_type == "errors":
            self._errors = {(e[1], e[2]): list(e) for e in data}
        elif msg_type == "add_error":
            for e in data:
                self._errors[(e[1], e[2])] = list(e)
        else:
            for e in data:
                self._errors.pop((e[1], e[2]), None)
        event = {"type": msg_type, "errors": [list(e) for e in data]}
        logger.info("%s: robot %s %s", self.name, msg_type, event["errors"])
        for cb in list(self._error_callbacks):
            try:
                cb(event)
            except Exception:
                logger.exception("%s: error callback failed", self.name)
        return True


def _parse_method(method: Any) -> WebRTCConnectionMethod:
    if method is None or method == "":
        return WebRTCConnectionMethod.LocalSTA
    if isinstance(method, WebRTCConnectionMethod):
        return method
    key = str(method).strip()
    aliases = {"sta": "LocalSTA", "localsta": "LocalSTA", "ap": "LocalAP", "localap": "LocalAP",
               "remote": "Remote", "sta-t": "Remote", "sta-l": "LocalSTA"}
    return WebRTCConnectionMethod[aliases.get(key.lower(), key)]
