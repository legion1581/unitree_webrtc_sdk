"""Robot microphone (receive) and speaker (send) over the WebRTC audio track.

For one-shot clips prefer :class:`~unitree_webrtc_sdk.go2.audiohub.audiohub_client.AudioHubClient`
(upload + play): a fresh WebRTC audio stream loses its first seconds on Go2
firmware, which :class:`AudioPlayer` hides with a silent warm-up.
"""

import asyncio
from typing import Any, Callable, Optional

from ..core import runtime
from ..core.channel import resolve_connection
from ..core.connection import RobotConnection


class AudioReceiver:
    """Microphone frames (``av.AudioFrame``, 48 kHz stereo s16) via ``callback(frame)``."""

    def __init__(self, connection: Optional[RobotConnection] = None):
        self.__conn = resolve_connection(connection)
        self.__remove = None

    def Start(self, callback: Callable[[Any], None]) -> None:
        if self.__remove is not None:
            return
        self.__remove = self.__conn.add_frame_listener("audio", callback)
        self.__conn.set_media_channel("audio", True)

    def Stop(self) -> None:
        if self.__remove is None:
            return
        self.__remove()
        self.__remove = None
        if self.__conn.is_connected:
            self.__conn.set_media_channel("audio", False)


class AudioPlayer:
    """Play local files on the robot speaker through the WebRTC audio track.

    Wraps ``unitree_webrtc_connect.QueuedAudioTrack``: files play back to back on
    one connection; the first one after :meth:`Start` waits ``warmup`` seconds.
    """

    def __init__(self, connection: Optional[RobotConnection] = None, warmup: float = 9.0):
        self.__conn = resolve_connection(connection)
        self.__warmup = warmup
        self.__track = None

    def Start(self) -> None:
        if self.__track is not None:
            return
        from unitree_webrtc_connect import QueuedAudioTrack
        self.__track = QueuedAudioTrack(warmup=self.__warmup)
        self.__conn.add_track(self.__track)

    async def play_async(self, path: str) -> None:
        """Queue ``path`` and wait until all of it was sent."""
        self.Start()
        await runtime.run_on(self.__conn.loop, self.__track.play(path))

    def Play(self, path: str) -> None:
        """Blocking :meth:`play_async`."""
        self.Start()
        runtime.call_blocking(self.__conn.loop, self.__track.play(path))

    def Clear(self) -> None:
        """Drop queued audio."""
        if self.__track is not None:
            runtime.call_soon(self.__conn.loop, self.__track.clear)
