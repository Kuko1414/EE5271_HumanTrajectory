# Vision-Based Person Following and Target Recovery

Yilin Wang and Feiyu Chen · EE 5271 · University of Minnesota

## Overview

When a person turns a corner, which way should a following robot look first?

We built a ROS 2 controller for a simulated wheeled robot and a MechDog quadruped. [YOLOv5s](https://github.com/ultralytics/yolov5/tree/v6.0) detects people, and [SORT](https://github.com/abewley/sort) links detections across frames. The robot steers toward the center of the person's bounding box and uses its height to adjust speed. When the track disappears, the robot stops advancing.

## Demo

**Webots · Three synchronized views (3×)**

The front camera shows what the robot detects. The rear and overhead views show how it responds during straight walking, a right turn, a long occlusion and a leftward crossing.

https://github.com/user-attachments/assets/96659a88-fb07-4602-b675-0d670699203b

**Webots · Leftward crossing (1×)**

A pedestrian crosses behind a screen from right to left. Using only the last observed bearing, M2-last searches right first. M2 also uses recent motion, so it searches left and finds the pedestrian sooner.

https://github.com/user-attachments/assets/6bfa41fb-6330-44ab-a85c-c22c7fa49660

**MechDog in the lab**

In the left panel (3×), MechDog follows a person moving side to side. The straight walk starts at 0:20. The right panel (1×) shows a separate onboard recording. The green box marks the person detected by YOLO. The yellow arrow shows the predicted search direction while MechDog stands still.

https://github.com/user-attachments/assets/52e87f3b-378a-47e0-8458-52cf073f1266

| 3D-printed Jetson enclosure | Assembled MechDog |
|:---:|:---:|
| <img src="media/jetson-enclosure.jpg" width="290" alt="Jetson Orin Nano Super in its printed enclosure"> | <img src="media/mechdog.jpg" width="290" alt="MechDog with the camera and Jetson mounted above its front sensors"> |

## Installation

Use Docker and Make on an x86-64 Linux machine. The image includes Webots R2025a, ROS 2 Humble and the ONNX detector.

```bash
make setup
```

## Usage

Run the default right turn with M2, or choose a scene and policy.

```bash
make demo
make demo SCENE=long POLICY=M0
```

Each headless run saves an annotated `demo.mp4` and a `result.json` summary in `output/<scene>-<policy>/`. Choose `normal`, `left`, `right`, `short` or `long`. The last two scenes use a screen to hide the pedestrian.

| Policy | Search behavior |
|---|---|
| `M0` | Wait in place. |
| `M1` | Start scanning to the left. |
| `M2` | Choose a direction from the last six target bearings and robot heading. |
| `M2-lock` | Add track identity and clothing colors to M2 for reacquisition. |

<details>
<summary>Run the camera and controller on a Jetson</summary>

Use ROS 2 Humble, a USB camera and the MechDog QMI8658 firmware in `jetson/mechdog/esp32/`.

```bash
sudo apt install ros-humble-usb-cam python3-colcon-common-extensions python3-serial python3-opencv python3-scipy python3-venv curl
./jetson/setup
./jetson/start
```

The default setup publishes commands on `/follow/cmd_vel` with the motors disabled. Set `CAMERA_DEVICE` and `MECHDOG_PORT` to change the default devices `/dev/video0` and `/dev/ttyUSB0`.

</details>

## Project Structure

- `src/follow/` — Detection, tracking and recovery
- `src/ros/` — ROS 2 interfaces and MechDog bridge
- `sim/` — Webots teaching wing and simulation controller
- `models/` — YOLOv5s weights and license
- `jetson/` — Camera startup, serial connection and ESP32 firmware
