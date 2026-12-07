"""Subscribe to the robot state topics, DDS-style.

DDS original: unitree_sdk2py/example/go2/low_level/read_lowstate.py
Over WebRTC rt/lowstate is the low-rate bridge copy (rt/lf/lowstate, ~1 Hz) and
messages are dicts with attribute access instead of IDL objects.
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection


def LowStateHandler(msg):
    print("rpy", msg.imu_state.rpy, "battery", msg.bms_state.soc, "% foot", msg.foot_force)


def SportModeStateHandler(msg):
    print("mode", msg.mode, "gait", msg.gait_type, "position", msg.position, "velocity", msg.velocity)


if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)

    low = ChannelSubscriber("rt/lowstate")
    low.Init(LowStateHandler, 10)
    sport = ChannelSubscriber("rt/sportmodestate")
    sport.Init(None, 1)                               # polled below
    for _ in range(5):
        time.sleep(1)
        SportModeStateHandler(sport.Read())
    low.Close()
    sport.Close()
    conn.close()
