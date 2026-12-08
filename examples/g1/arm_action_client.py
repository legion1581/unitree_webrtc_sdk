"""G1 arm gestures and taught actions (arm service).

The robot must be walking or running (LocoClient.Start() / Run()). Type a gesture name from the
list, a number for a preset id, or "custom <name>" for a taught action.
"""

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection, rpc_error_description
from unitree_webrtc_sdk.g1.arm.g1_arm_action_api import ARM_ACTION_RELEASE, action_map
from unitree_webrtc_sdk.g1.arm.g1_arm_action_client import ArmActionStateMonitor, G1ArmActionClient

if __name__ == "__main__":
    print("WARNING: Please ensure there are no obstacles around the robot while running this example.")
    input("Press Enter to continue...")
    conn = RobotConnection.from_env(robot="G1").connect()
    ChannelFactoryInitialize(conn)

    arm = G1ArmActionClient()
    arm.SetTimeout(10.0)
    arm.Init()
    state = ArmActionStateMonitor().Start(lambda s: print(f"  [arm {s['id']} {s['name']} holding={s['holding']}]"))

    code, (presets, taught) = arm.GetActionList()
    print("presets:", ", ".join(f"{a['id']} {a['name']}" for a in presets))
    print("taught :", ", ".join(f"{a['name']} ({a['time']} s)" for a in taught) or "-")
    print("names  :", ", ".join(action_map))

    try:
        while True:
            choice = input("gesture (name / id / custom <name> / release): ").strip()
            if not choice:
                continue
            if choice.startswith("custom "):
                ret = arm.ExecuteCustomAction(choice[7:])
            elif choice == "release":
                ret = arm.ExecuteAction(ARM_ACTION_RELEASE)
            elif choice.isdigit():
                ret = arm.ExecuteAction(int(choice))
            elif choice in action_map:
                ret = arm.ExecuteAction(action_map[choice])
            else:
                print("unknown gesture")
                continue
            print(f"ret={ret} {rpc_error_description(ret) if ret else ''}")
    except (KeyboardInterrupt, EOFError):
        arm.ExecuteAction(ARM_ACTION_RELEASE)
    finally:
        state.Stop()
        conn.close()
