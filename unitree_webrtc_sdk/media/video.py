"""Live camera over the WebRTC video track (H.264, decoded by aiortc)."""

import asyncio
import queue
from typing import Any, Callable, Optional

from ..core.channel import resolve_connection
from ..core.connection import RobotConnection


class VideoStream:
    """Front camera frames.

    Callback style (runs on the connection's loop thread)::

        vs = VideoStream(conn)
        vs.Start(lambda frame: ...)        # frame: av.VideoFrame

    Polling style::

        vs.Start()
        img = vs.Read(timeout=2)           # numpy BGR image (needs numpy), or None
    """

    def __init__(self, connection: Optional[RobotConnection] = None, queue_len: int = 1):
        self.__conn = resolve_connection(connection)
        self.__queue: "queue.Queue" = queue.Queue(maxsize=max(1, queue_len))
        self.__callback: Optional[Callable[[Any], None]] = None
        self.__remove = None

    def Start(self, callback: Optional[Callable[[Any], None]] = None) -> None:
        if self.__remove is not None:
            return
        self.__callback = callback
        self.__remove = self.__conn.add_frame_listener("video", self.__on_frame)
        self.__conn.set_media_channel("video", True)

    def Stop(self) -> None:
        if self.__remove is None:
            return
        self.__remove()
        self.__remove = None
        if self.__conn.is_connected:
            self.__conn.set_media_channel("video", False)

    def Read(self, timeout: Optional[float] = None, format: str = "bgr24"):
        """Latest frame as a numpy array (``format`` as in ``av.VideoFrame.to_ndarray``), or None."""
        frame = self.ReadFrame(timeout)
        return None if frame is None else frame.to_ndarray(format=format)

    def ReadFrame(self, timeout: Optional[float] = None):
        """Latest ``av.VideoFrame``, or None on timeout."""
        try:
            return self.__queue.get(timeout=timeout)
        except queue.Empty:
            return None

    async def frames(self):
        """Async iterator of ``av.VideoFrame`` (polls the queue without blocking the loop)."""
        while self.__remove is not None:
            frame = await asyncio.to_thread(self.ReadFrame, 0.5)
            if frame is not None:
                yield frame

    def __on_frame(self, frame) -> None:
        if self.__callback is not None:
            self.__callback(frame)
            return
        while True:
            try:
                self.__queue.put_nowait(frame)
                return
            except queue.Full:
                try:
                    self.__queue.get_nowait()
                except queue.Empty:
                    pass

    def __enter__(self):
        self.Start()
        return self

    def __exit__(self, *exc):
        self.Stop()
