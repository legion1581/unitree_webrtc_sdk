# Examples

Every example reads the robot from the environment:

```sh
export UNITREE_ROBOT_IP=192.168.123.161      # or UNITREE_SERIAL_NUMBER for discovery
export UNITREE_AES_KEY=<32 hex chars>         # the robot's AES key, needed for local connections
export UNITREE_ROBOT=Go2                      # Go2, As2, R1, G1 or H2 (default Go2)
python examples/go2/vui_client.py
```

| Folder | Robot | Scripts |
|---|---|---|
| `common/` | any | asyncio usage, several robots in one program, robot fault reports |
| `go2/` | Go2 | sport (motion menu), VUI, audio hub, front camera, lidar, state topics, obstacle avoidance, service list, wireless controller |
| `as2/` | As2 | sport (motion menu), audio, front camera, state topics |
| `r1/` | R1 | loco (motion menu), arm gestures, audio, state topics |
| `g1/` | G1 | loco (motion menu, mimic motions), arm gestures, audio, head camera, state topics |
| `h2/` | H2 | loco (motion menu, dances), arm gestures, audio, state topics |

The motion examples move the robot: keep clear space around it.
