"""Several robots from one program: one RobotConnection per robot, clients bound explicitly.

    python examples/common/multi_robot.py 192.168.123.161=<aes_key> 192.168.123.162=<aes_key>
"""

import sys
from concurrent.futures import ThreadPoolExecutor

from unitree_webrtc_sdk import RobotConnection
from unitree_webrtc_sdk.go2.vui.vui_client import VuiClient

if __name__ == "__main__":
    robots = []
    for arg in sys.argv[1:]:
        ip, _, key = arg.partition("=")
        robots.append(RobotConnection(ip, aes_key=key or None))

    with ThreadPoolExecutor() as pool:               # connect in parallel
        list(pool.map(RobotConnection.connect, robots))

    for conn in robots:
        vui = VuiClient(conn)                        # bound to this robot, no global default
        vui.Init()
        print(conn.name, "volume", vui.GetVolume())
        vui.SetLed("green", time=2)

    for conn in robots:
        conn.close()
