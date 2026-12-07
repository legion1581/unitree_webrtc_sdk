"""asyncio style: Async* clients and a connection living on your own event loop."""

import asyncio

from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.robot_state.robot_state_client import AsyncRobotStateClient
from unitree_webrtc_sdk.go2.vui.vui_client import AsyncVuiClient


async def main():
    async with RobotConnection.from_env() as conn:
        vui, rsc = AsyncVuiClient(conn), AsyncRobotStateClient(conn)
        vui.Init()
        rsc.Init()
        (code_v, volume), (code_s, services) = await asyncio.gather(vui.GetVolume(), rsc.ServiceList())
        print("volume", volume, "services running:", sum(s.status == 0 for s in services or []))


if __name__ == "__main__":
    asyncio.run(main())
