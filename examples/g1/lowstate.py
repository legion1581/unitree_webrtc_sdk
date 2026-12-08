"""Subscribe to the G1 state topics, DDS-style.

Over WebRTC rt/lowstate is the low-rate bridge copy (rt/lf/lowstate) and
messages are dicts with attribute access instead of IDL objects.
"""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection

ARM_BUILD = {4: "23-DoF", 5: "29-DoF", 6: "27-DoF"}


def LowStateHandler(msg):
    temps = [m.temperature for m in msg.motor_state[:6]]
    print("arm build", ARM_BUILD.get(msg.mode_machine, msg.mode_machine),
          "rpy", msg.imu_state.rpy, "left leg motor temps", temps)


def BmsHandler(msg):
    print("battery", msg.soc, "% current", msg.current, "mA")


if __name__ == "__main__":
    conn = RobotConnection.from_env(robot="G1").connect()
    ChannelFactoryInitialize(conn)

    low = ChannelSubscriber("rt/lowstate")
    low.Init(LowStateHandler, 10)
    bms = ChannelSubscriber("rt/lf/bmsstate")
    bms.Init(BmsHandler, 1)
    fsm = ChannelSubscriber("rt/sportmodestate")
    fsm.Init(None, 1)                                 # polled below
    for _ in range(5):
        time.sleep(1)
        print("fsm_id", (fsm.Read(1.0) or {}).get("fsm_id"))
    for sub in (low, bms, fsm):
        sub.Close()
    conn.close()
