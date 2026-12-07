from typing import Any, Callable, Optional

from ...core import runtime
from ...core.channel import ChannelSubscriber, resolve_connection
from ...core.connection import RobotConnection
from .lidar_api import *


class LidarClient:
    """L1 lidar voxel map over WebRTC.

    ``Start(callback)`` turns traffic saving off, switches the lidar on and
    delivers decoded voxel maps (``{"positions", "uvs", "indices", ...}`` from the
    transport's decoder, plus ``origin`` / ``resolution`` metadata).
    """

    def __init__(self, connection: Optional[RobotConnection] = None, decoder: str = "libvoxel"):
        self.__conn = resolve_connection(connection)
        self.__decoder = decoder
        self.__sub: Optional[ChannelSubscriber] = None

    def SwitchSet(self, on: bool) -> None:
        self.__conn.publish(LIDAR_SWITCH_TOPIC, "on" if on else "off")

    def Start(self, callback: Callable[[Any], None]) -> None:
        """Blocking start (not from the connection's own loop; use :meth:`start_async` there)."""
        runtime.call_blocking(self.__conn.loop, self.start_async(callback))

    async def start_async(self, callback: Callable[[Any], None]) -> None:
        if self.__sub is not None:
            return
        dc = self.__conn.datachannel
        if dc is not None and self.__decoder:
            dc.set_decoder(self.__decoder)
        await self.__conn.set_traffic_saving(False)
        self.SwitchSet(True)
        self.__sub = ChannelSubscriber(LIDAR_VOXEL_MAP_TOPIC, connection=self.__conn)
        self.__sub.Init(callback)

    def Stop(self, switch_off: bool = False) -> None:
        if self.__sub is not None:
            self.__sub.Close()
            self.__sub = None
        if switch_off:
            self.SwitchSet(False)
