# Jetson 上的前向 USB 摄像头

Humble 的 `usb_cam` 通过 V4L2 采集 iC700 的原生 640×480 YUYV，再转换成 RGB 并发布时间戳。启动脚本按 USB 序列号选取采集端点 `video-index0`，在启动时解析实际设备编号。ROS 节点名为 `/camera/front_camera`。

| 话题 | 类型 | 用途 |
| --- | --- | --- |
| `/camera/image_raw` | `sensor_msgs/msg/Image` | 640×480、`rgb8`，每行 1920 字节，用于 Jetson 本机视觉处理 |
| `/camera/camera_info` | `sensor_msgs/msg/CameraInfo` | 与图像时间戳一致，光学坐标系 `camera_optical_frame` |
| `/camera/image_raw/compressed` | `sensor_msgs/msg/CompressedImage` | JPEG，适合 Wi-Fi 预览 |

在 Jetson 上查看或控制已经部署的服务：

```bash
source /opt/ros/humble/setup.bash
systemctl status "ee5271-camera@$USER" --no-pager
ros2 topic hz /camera/image_raw
ros2 topic echo /camera/camera_info --once
sudo systemctl stop "ee5271-camera@$USER"
sudo systemctl start "ee5271-camera@$USER"
```

服务以普通用户身份运行，本次部署为手动启动，SSH 退出后继续发布。2026-12-09 验收时，设备协商模式为 640×480 @ 30 Hz；Jetson 在约 10 秒内收到 150 帧不同图像，按图像时间戳实测 15.39 Hz。150 帧均收到同时间戳的相机信息。项目电脑在 ROS domain 0 通过 Wi-Fi 实际解码了压缩图像。

相机标定文件位置为 `~/.ros/camera_info/mechdog_front.yaml`。当前没有该相机的标定文件，`CameraInfo.k[0]` 为零。Webots 送入 `/follow_frame` 的是方形 `bgra8` 图像，Jetson 送入 480p `rgb8`。跟随器按实际编码解码，并对矩形图像等比补边及反算框坐标。[Jetson 跟随话题](../mechdog/README.md)

## 在同型设备重新部署

在 Jetson 仓库根目录执行：

```bash
sudo apt install ros-humble-usb-cam v4l-utils
bash jetson/camera/build-clock
sudo install -D -m 0755 jetson/camera/start /usr/local/lib/ee5271/usb-camera
sudo install -m 0644 jetson/camera/ee5271-camera@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start "ee5271-camera@$USER"
```

Humble 的 usb_cam 0.8.1 在把 V4L2 单调时钟换算到 ROS 时间时，多除了一次 1000，使帧龄随服务启动时刻变化。上面的构建在用户目录应用上游的一行修正，保留原始采集时间。重新部署后以新收到的图像 header 和接收时刻核对帧龄。[上游修正 #267](https://github.com/ros-drivers/usb_cam/pull/267)

在其他 USB 采集设备上前台运行时，可用 `CAMERA_DEVICE=/dev/video0 ./jetson/camera/start` 指定端点。使用同一摄像头前先停止后台相机服务。
