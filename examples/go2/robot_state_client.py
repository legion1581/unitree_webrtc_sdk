"""List services and watch their state reports on rt/servicestate."""

import time

from unitree_webrtc_sdk import ChannelFactoryInitialize, ChannelSubscriber, RobotConnection
from unitree_webrtc_sdk.go2.robot_state.robot_state_client import RobotStateClient

if __name__ == "__main__":
    conn = RobotConnection.from_env().connect()
    ChannelFactoryInitialize(conn)

    rsc = RobotStateClient()
    rsc.Init()

    code, services = rsc.ServiceList()
    for s in services or []:
        print(f"{s.name:<30} {'running' if s.status == 0 else 'stopped':<8} protect={s.protect}")

    sub = ChannelSubscriber("rt/servicestate")
    sub.Init(lambda msg: print("report:", str(msg)[:100]))
    rsc.SetReportFreq(1, 5)
    time.sleep(5)
    sub.Close()
    conn.close()
