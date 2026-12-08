"""Interactive G1 motion menu (sport service).

Type an id or name; "list" shows the menu. From power-on (robot hung or held):
damp -> stand up -> start. "mimic <id>" plays a whole-body motion from the list.
Ctrl+C sends StopMove and exits.
"""

from unitree_webrtc_sdk import ChannelFactoryInitialize, RobotConnection, rpc_error_description
from unitree_webrtc_sdk.g1.loco.g1_loco_client import LocoClient
from unitree_webrtc_sdk.g1.loco.g1_loco_state import LocoStateMonitor

if __name__ == "__main__":
    print("WARNING: Please ensure there are no obstacles around the robot while running this example.")
    input("Press Enter to continue...")
    conn = RobotConnection.from_env(robot="G1").connect()
    ChannelFactoryInitialize(conn)          # DDS: ChannelFactoryInitialize(0, "eth0")

    loco = LocoClient()
    loco.SetTimeout(10.0)
    loco.Init()
    mon = LocoStateMonitor().Start(lambda fsm_id, name: print(f"  [fsm {fsm_id} {name}]"))

    options = {
        "damp": loco.Damp,
        "zero torque": loco.ZeroTorque,
        "stand up": loco.StandUp,
        "start": loco.Start,
        "run": loco.Run,
        "move forward": lambda: loco.Move(0.3, 0, 0),           # 1 s
        "move backward": lambda: loco.Move(-0.3, 0, 0),
        "move lateral": lambda: loco.Move(0, 0.2, 0),
        "move rotate": lambda: loco.Move(0, 0, 0.6),
        "walk 3 s": lambda: loco.SetVelocity(0.3, 0, 0, 3.0),
        "stop_move": loco.StopMove,
        "wave hand": loco.WaveHand,
        "wave hand with turning": lambda: loco.WaveHand(True),
        "shake hand": loco.ShakeHand,
        "squat": loco.StandUp2Squat,
        "squat to stand up": loco.Squat2StandUp,
        "get up": loco.GetUp,
        "list mimic motions": loco.GetMimicMotions,
        "stop mimic motion": loco.StopMimicMotion,
        "get fsm id": loco.GetFsmId,
        "get fsm mode": loco.GetFsmMode,
    }
    names = list(options)

    try:
        while True:
            choice = input("Enter id or name (list): ").strip()
            if choice == "list":
                for i, name in enumerate(names):
                    print(f"{name}, id: {i}")
                continue
            if choice.startswith("mimic "):
                ret = loco.PlayMimicMotion(int(choice[6:]))
                print(f"{choice}: ret={ret} fsm={mon.fsm_id} {mon.name}")
                continue
            name = names[int(choice)] if choice.isdigit() and int(choice) < len(names) else choice
            if name not in options:
                print("No matching test option found.")
                continue
            ret = options[name]()
            if name == "list mimic motions" and ret[0] == 0:
                for mid, m in sorted(ret[1].items()):
                    print(f"  {mid}  {m['name']}  ({m['duration']:.1f} s)")
                continue
            code = ret[0] if isinstance(ret, tuple) else ret
            print(f"{name}: ret={ret} {rpc_error_description(code) if code else ''} fsm={mon.fsm_id} {mon.name}")
    except (KeyboardInterrupt, EOFError):
        loco.StopMove()
    finally:
        mon.Stop()
        conn.close()
