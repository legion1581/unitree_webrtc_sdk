"""Drive through the obstacle-avoidance planner (the robot must be standing).

DDS original: unitree_sdk2py/example/obstacles_avoid/obstacles_avoid_move.py
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection
from unitree_webrtc_sdk.go2.obstacles_avoid.obstacles_avoid_client import ObstaclesAvoidClient

if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)

    client = ObstaclesAvoidClient()
    client.SetTimeout(3.0)
    client.Init()

    print("enable avoidance:", client.SwitchSet(True), client.SwitchGet())
    client.UseRemoteCommandFromApi(True)          # follow Move() instead of the remote
    try:
        t0 = time.time()
        while time.time() - t0 < 3.0:              # walk forward 3 s, 0.3 m/s
            client.Move(0.3, 0.0, 0.0)
            time.sleep(0.02)
        client.Move(0.0, 0.0, 0.0)
    finally:
        client.UseRemoteCommandFromApi(False)
    conn.close()
