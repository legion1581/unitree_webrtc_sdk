"""L1 lidar voxel map (decoded point positions) and odometry pose.

DDS original: unitree_sdk2py/example/go2/high_level/go2_utlidar_switch.py
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection
from unitree_webrtc_sdk.go2.lidar.lidar_api import LIDAR_ROBOT_POSE_TOPIC
from unitree_webrtc_sdk.go2.lidar.lidar_client import LidarClient


def on_map(msg):
    points = msg.data["positions"]                  # flat [x, y, z, x, y, z, ...]
    print(f"voxel map: {len(points) // 3} points, origin {msg.origin}, resolution {msg.resolution}")


if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)

    pose = ChannelSubscriber(LIDAR_ROBOT_POSE_TOPIC)
    pose.Init(None, 1)

    lidar = LidarClient()
    lidar.Start(on_map)
    for _ in range(10):
        p = pose.Read(1)
        if p:
            print("pose", p.pose.position)
        time.sleep(1)
    lidar.Stop()
    conn.close()
