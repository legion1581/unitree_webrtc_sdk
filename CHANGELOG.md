# Changelog

All notable changes to `unitree-webrtc-sdk`. The SDK targets the latest firmware of every robot.

## Unreleased

### Added

- R1, G1 and H2: `VuiClient` / `AsyncVuiClient`, second names for the `voice` client (`AudioClient`). VUI = voice user interface.

### Changed

- Docs: the R1, G1 and H2 "Audio" pages are now "Audio & VUI" and say that the Go2-style `vui` service is not reachable over WebRTC on these robots.

## 1.3.1 — 2026-12-08

### Changed

- As2 and H2 are passed to the transport under their own names (cloud namespace, multicast discovery by serial number). Requires `unitree_webrtc_connect` 2.4.0.

## 1.3.0 — 2026-12-08

### Added

- **H2**: `h2.loco` (FSM states, the three walking controllers, velocity, lie down / get up, handshake, dances, `LocoStateMonitor`), `h2.arm` (gestures with `ArmActionStateMonitor`, taught actions), voice, GPT, robot type, bash runner, robot state, config, remote connection, wireless controller.
- `examples/h2/` and `examples/as2/lowstate.py`.
- `CHANGELOG.md`.

### Changed

- Docs: H2 section with 3D animations; every motion API and FSM state of every robot now has an animation; the animation player starts in front of the robot, interpolates between frames for smooth motion and has balanced lighting.
- Docs and README: robots listed in one order everywhere (Go2, As2, R1, G1, H2).
- `as2.audio.audio_api` and `h2.audio.h2_audio_api` carry the voice constants, like the other robots.

## 1.2.0 — 2026-12-08

### Added

- **G1** (Air / EDU): loco (FSM states, walking, balance modes, squat / sit / lie down and get up), `LocoStateMonitor`, mimic motions, arm gestures with `ArmActionStateMonitor`, voice, audio hub, GPT, head camera, robot type, bash runner, robot state, config, remote connection, wireless controller.
- **As2** (Air / Pro / EDU): sport (FSM states, gaits and speed level, body height and posture, side gaits, hand stand, biped stand, sit, gestures and dances, auto-recovery, joystick switch), `SportStateMonitor`, voice, VUI, audio hub, front camera and WebRTC audio, robot type, bash runner, 4G, robot state, config, remote connection, wireless controller.
- Docs: G1 and As2 sections with 3D animations of the motion APIs.

## 1.1.0 — 2026-12-07

### Added

- **R1** (Air / Pro / EDU): loco (FSM states, velocity, dances, lie down / get up, sit), `LocoStateMonitor`, arm gestures and taught actions, voice, audio hub with `AudioPlayer`, GPT, robot type, bash runner, video, robot state, config, remote connection, wireless controller.

### Fixed

- `pip install "unitree-webrtc-sdk[audio]"` on Python 3.13+.

## 1.0.0 — 2026-12-07

First release.

- **Go2** (Air / Pro / EDU): every high-level service (sport with current-mode tracking, motion switcher, VUI, audio hub, video, robot state, obstacle avoidance, config, UWB, bash runner, 4G, GPT, pet, remote connection), topics, lidar, wireless controller, live camera / microphone / speaker.
- Blocking and asyncio clients, multi-robot connections.
