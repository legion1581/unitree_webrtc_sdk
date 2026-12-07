# Lidar · Go2

The L1 lidar over WebRTC: the compressed 3-D voxel map around the robot, the lidar odometry pose, the lidar status, and the lidar on/off switch.

| | |
|---|---|
| Helper | `unitree_webrtc_sdk.go2.lidar.lidar_client.LidarClient` |
| Constants | `unitree_webrtc_sdk.go2.lidar.lidar_api` |
| Topics | `rt/utlidar/voxel_map_compressed`, `rt/utlidar/robot_pose`, `rt/utlidar/lidar_state`, `rt/utlidar/switch` |

Raw point clouds (`rt/utlidar/cloud`, `rt/utlidar/cloud_deskewed`) and the height map are **not** forwarded over WebRTC. The voxel map is what the app displays.

## LidarClient

```python
LidarClient(connection=None, decoder="libvoxel")
```

`LidarClient` is not an RPC client. It wraps the lidar topics and does not need `Init()`.

| Method | Description |
|---|---|
| `Start(callback)` | Blocking. Turns the bridge's traffic saving off (needed for the voxel map), switches the lidar on, selects the decoder and subscribes to `rt/utlidar/voxel_map_compressed`. Every decoded map goes to `callback(msg)` on the connection's loop thread. Calling it again does nothing. Do not call it from the connection's loop; use `start_async` there. |
| `await start_async(callback)` | Same, as a coroutine. |
| `SwitchSet(on)` | Publish `"on"` / `"off"` on `rt/utlidar/switch` (spins the lidar up or down). |
| `Stop(switch_off=False)` | Unsubscribe. With `switch_off=True`, also switch the lidar off. |

### Decoders

The voxel map arrives compressed. The transport decodes it before your callback runs. `decoder` selects how:

| `decoder` | `msg.data` contents |
|---|---|
| `"libvoxel"` (default) | `point_count`, `face_count`, `positions` (flat numpy uint8 array of x, y, z vertex triplets), `uvs`, `indices` (mesh faces), as the app renders it |
| `"native"` | `points`: numpy array of shape (N, 3), voxel centres in metres (odometry frame) |

### Message

The callback receives the voxel map message (`Msg`):

| Field | Description |
|---|---|
| `resolution` | Voxel size, m |
| `origin` | Map origin [x, y, z], m |
| `src_size` | Size of the uncompressed voxel data |
| `data` | Decoded result (table above) |

```python
import time
from unitree_webrtc_sdk import RobotConnection, ChannelFactoryInitialize, ChannelSubscriber
from unitree_webrtc_sdk.go2.lidar.lidar_api import LIDAR_ROBOT_POSE_TOPIC
from unitree_webrtc_sdk.go2.lidar.lidar_client import LidarClient

def on_map(msg):
    positions = msg.data["positions"]                 # flat [x, y, z, x, y, z, ...]
    print(f"{len(positions) // 3} vertices, origin {msg.origin}, resolution {msg.resolution}")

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
```

With the `"native"` decoder:

```python
lidar = LidarClient(decoder="native")
lidar.Start(lambda msg: print(msg.data["points"].shape))     # (N, 3)
```

## Topics

### rt/utlidar/voxel_map_compressed

Compressed voxel map. Use `LidarClient` (which also turns traffic saving off). Subscribing with a bare `ChannelSubscriber` gives the same decoded message, but only after `await conn.set_traffic_saving(False)`.

### rt/utlidar/robot_pose

Lidar odometry pose (`geometry_msgs/PoseStamped`):

| Field | Description |
|---|---|
| `header.stamp.sec`, `header.stamp.nanosec` | Time stamp |
| `header.frame_id` | Frame name |
| `pose.position.x/y/z` | Position in the odometry frame, m |
| `pose.orientation.x/y/z/w` | Orientation quaternion |

### rt/utlidar/lidar_state

Lidar status (`LidarState_`):

| Field | Description |
|---|---|
| `stamp` | Time stamp, s |
| `firmware_version`, `software_version`, `sdk_version` | Version strings |
| `sys_rotation_speed`, `com_rotation_speed` | Lidar rotation speed values |
| `error_state` | 0x01 rotation speed abnormal, 0x02 point cloud abnormal, 0x04 serial data abnormal |
| `cloud_frequency`, `cloud_packet_loss_rate`, `cloud_size`, `cloud_scan_num` | Point cloud stream statistics |
| `imu_frequency`, `imu_packet_loss_rate`, `imu_rpy` | Lidar IMU statistics and attitude |
| `serial_recv_stamp`, `serial_buffer_size`, `serial_buffer_read` | Serial link statistics |

### rt/utlidar/switch

Publish-only. The string `"on"` or `"off"`. Use `LidarClient.SwitchSet(on)`.

## Notes

- Traffic saving is a bridge setting of the WebRTC session. After `LidarClient.Start` it stays off for that connection until you turn it back on with `await conn.set_traffic_saving(True)`.
- `Stop()` without `switch_off` leaves the lidar spinning, so it is ready for the next `Start` and for obstacle avoidance.
