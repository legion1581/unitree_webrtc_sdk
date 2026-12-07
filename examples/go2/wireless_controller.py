"""Virtual remote: push the left stick forward for 2 s, then release.

The robot must be standing; obstacle avoidance (if on) still applies.
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection
from unitree_webrtc_sdk.go2.wireless_controller.wireless_controller import WirelessController

if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)

    with WirelessController(rate_hz=20) as pad:     # publishes until Stop()/exit
        pad.Set(ly=0.5)                              # forward, half speed
        time.sleep(2)
        pad.Set(rx=0.5)                              # turn
        time.sleep(1)
    conn.close()
