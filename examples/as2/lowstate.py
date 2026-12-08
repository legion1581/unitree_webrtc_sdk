"""Subscribe to the As2 state topics, DDS-style.

Over WebRTC rt/lowstate is the low-rate bridge copy (rt/lf/lowstate, ~1 Hz) and
messages are dicts with attribute access instead of IDL objects.
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection


def LowStateHandler(msg):
    temps = [m.temperature for m in msg.motor_state[:3]]
    print("rpy", msg.imu_state.rpy, "front-right leg motor temps", temps)


def SportModeStateHandler(msg):
    print("mode", msg.mode, "progress", msg.progress, "position", msg.position, "velocity", msg.velocity)


def BmsHandler(msg):
    print("battery", msg.soc, "% current", msg.current, "mA")


if __name__ == "__main__":
    conn = RobotConnection.from_env(robot="As2").connect()
    ChannelFactoryInitialize(conn)

    low = ChannelSubscriber("rt/lowstate")
    low.Init(LowStateHandler, 10)
    bms = ChannelSubscriber("rt/lf/bmsstate")
    bms.Init(BmsHandler, 1)
    sport = ChannelSubscriber("rt/sportmodestate")
    sport.Init(None, 1)                               # polled below
    for _ in range(5):
        time.sleep(1)
        SportModeStateHandler(sport.Read())
    for sub in (low, bms, sport):
        sub.Close()
    conn.close()
