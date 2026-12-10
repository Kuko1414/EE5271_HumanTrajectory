# MechDog 真机 ROS 2 接口

Jetson 运行 ROS 2 Humble、相机、YOLO/SORT、跟随状态机和串口桥。ESP32 执行步态。Webots 每个仿真步把 RGB、轮编码器偏航和前向激光净距送进 `/follow_frame`；真机由 `frame_client` 使用最新相机帧、前向超声波和可用的板载偏航调用同一服务。

| 接口 | 类型 | 方向、单位和含义 |
| --- | --- | --- |
| `/camera/image_raw`、`/camera/camera_info` | `sensor_msgs/Image`、`CameraInfo` | USB 摄像头发布 640×480 RGB 与标定信息。视觉端等比补边到网络尺寸，再将框映射回原图像素。 |
| `/mechdog/front_range` | `sensor_msgs/Range` | 前向超声波，m，`front_sonar_link`。模块标称 0.02–4.00 m，15°。零、饱和或量程外按无有效测量发布 NaN，并禁止前进。 |
| `/mechdog/rpy` | `geometry_msgs/Vector3Stamped` | `mechdog_imu_link`，板载 X/Y 倾角，单位 rad。官方程序的 z 为 NaN。使用下述扩展后 z 为上电后的连续相对偏航，左转为正，须在安装姿态下核对。 |
| `/mechdog/battery` | `sensor_msgs/BatteryState` | 电压 V。未知的电流、电量比例和容量填 NaN。 |
| `/cmd_vel` | `geometry_msgs/Twist` | 串口桥订阅机体前向 `linear.x`（m/s）和左转 `angular.z`（rad/s），转换为离散步态。 |
| `/mechdog/gait_command`、`/mechdog/motion_enabled` | `std_msgs/UInt8`、`Bool` | 最近写入串口的档号和当前解锁状态。档号是发送记录；实际位移须由实测获得。 |
| `/mechdog/enable_motion` | `std_srvs/SetBool` 服务 | 每次启动默认 false。解锁同时清掉旧命令，等待新 Twist。false 立即写停车指令。 |
| `/follow_frame` | `recovery_interfaces/srv/FollowFrame` | 复用原决策服务。真实图像保留采集时间戳。本机视觉支持有行填充的 RGB/BGR/BGRA/RGBA 8 位图像。 |
| `/follow/decision` | `recovery_interfaces/msg/FollowDecision` | 正常决策包含相机 header、状态、原图 `[x1,y1,x2,y2]`、SORT ID、检测标志、推理耗时及 Twist。无目标 ID 为 −1。等待/超时事件发零速度。 |
| `/follow/cmd_vel` | `geometry_msgs/Twist` | 默认的影子输出。可观察视觉控制器打算如何移动，串口桥只监听 `/cmd_vel`。 |

### 板端操作

在 Jetson 登录后执行：

```bash
source /opt/ros/humble/setup.bash
source ~/ee5271-hardware/.runtime/robot-ws/install/setup.bash
ros2 topic echo /mechdog/front_range --once
ros2 topic echo /mechdog/rpy --once
ros2 topic echo /mechdog/battery --once
ros2 topic echo /follow/decision --once
ros2 topic info /cmd_vel -v
ros2 service call /mechdog/enable_motion std_srvs/srv/SetBool '{data: false}'
```

本次部署使用手动启动的系统服务。重启 Jetson 后，`sudo systemctl start ee5271-follow@$USER` 一并启动相机与串口服务。只看遥测可启动 `ee5271-mechdog@$USER`。安装目录为 `~/ee5271-hardware`，串口服务以普通用户及附加 `dialout` 组运行，独占按序列号选择的 FT232R。手工串口调试前先关闭串口服务。

### 步态与时效

- 向前请求接受 `0.015 ≤ linear.x ≤ 0.22`、`|angular.z| ≤ 0.55`。直行档 3。转向量绝对值小于 0.04 时直行，0.04–0.13 时用小弧，0.13 及以上用大弧。向左小／大弧对应 4／5，向右小／大弧对应 2／1。各档的真实速度和转弯半径需在地面标定。纯旋转、倒车及其他自由度请求均写 0 档，避免把仿真的原地搜索执行成向前走弧线。
- 桥使用单调时钟。最近一次 Twist 超过 0.30 s、有效测距超过 0.55 s 或前方小于 0.38 m 均停车。正常退出时重复写停止，systemd 服务退出后再做一次停车写入。**原厂从机接到运动档后可持续运动。如果控制线物理拔掉，Jetson 发出的停止字节无法送达。** 使用原厂程序前请现场看护并能立即停机。
- 默认 M0 可用图像和净距做跟随／丢失等待。M1、M2 和双人方法需要真实偏航。适配器用距离图像采集时刻最近的实测偏航（相差至多 0.20 s），以及最新净距。没有偏航时输出 `WAIT_YAW`；无有效净距为 `WAIT_RANGE`。相机超过 0.30 s 没有新帧、采集时间太旧、服务断开或结果到达时帧龄超过 0.50 s，均发零。一次最多有一个未完成请求。
- 真机相机尚未标定。当前沿用仿真水平视场角 1.04 rad 和框高目标 0.65，供影子试跑。实测视场角与合适的全身框高后，在 Jetson 项目根目录的 `.env` 设置 `HORIZONTAL_FOV`、`TARGET_HEIGHT`。相机帧不提供真实人机距离，原 Webots 真值评分和轮式里程计不移植为传感器数据。
- 实际跟随需现场单独启用：在 `/etc/default/ee5271-mechdog` 中指定 `MECHDOG_FOLLOW_OUTPUT=/cmd_vel` 并重启视觉服务，再由操作者用 `/mechdog/enable_motion` 主动解锁。选择策略用 `MECHDOG_POLICY=M0` 等。只保留一个运动命令来源。

### 仅用狗的内置 IMU 取得 yaw

当前官方从机通过功能 5 返回 X/Y 倾角。附带的[可选 ESP32 程序](esp32/main.py)使用原厂 MicroPython 库，从 MPU6050 的 Z 轴陀螺寄存器读取原始值和量程，上电静止约 2 s 估计偏置，积分得到短时相对偏航。新功能 7 的返回格式为 `CMD|7|x_deg|y_deg|yaw_deg|$`。程序还在 ESP32 本地对运动命令实施 350 ms 续约超时。此项目专用脚本提供前进档、停车和传感器查询；换回厂商应用可恢复其其他功能。

程序已放在 Jetson 的 `~/ee5271-hardware/jetson/mechdog/esp32/main.py`，本次部署未改写主控。要采用它，先停用底盘并备份狗上当前的 `main.py`，通过主控编程口用 Hiwonder Python Editor 上传并重启。保持静止完成零偏采样，然后设置 `MECHDOG_EXTENDED_IMU=true` 到 `/etc/default/ee5271-mechdog`，重启串口服务。保持未解锁，手动向左转动机身约 90°，观察 `/mechdog/rpy.vector.z` 是否增加约 1.57 rad，再检查静止漂移。上板后仍须验收 MPU 地址／轴向和断通信停车；对于真实 M1/M2 还须实现并测量能近似原地旋转的步态。

### 板端验收

**2026-12-10 验收记录。** 在当前官方串口程序上，16 秒观测窗口实测测距约 4.8 Hz、X/Y 倾角约 3.3 Hz、电压约 1.6 Hz。M0 影子模式有效推理约 7.6 Hz，推理中位数 73 ms，从采集到订阅决策中位数约 388 ms。窗口内出现过 `STALE_IMAGE` 零输出。真机一直未解锁。本机伪串口和独立 ROS 域测试了五个向前步态、近障、输入中断、超时、停步与缺 yaw；640×480 已知行人图通过了三帧确认和原图坐标回映。Webots 原右转 M2 回归为 9.24 s。上述测试未测量地面步速、转弯半径或断线滑行距离。

### 重新部署

将仓库（含 ONNX 与 `.env.example`）放在 Jetson 的 `~/ee5271-hardware`。先按相机文档安装相机服务，然后运行：

```bash
cd ~/ee5271-hardware
sudo apt install python3-colcon-common-extensions python3-serial python3-venv python3-opencv python3-scipy curl ros-humble-rosidl-default-generators ros-humble-ament-cmake
./jetson/mechdog/setup
sudo install -m 0644 jetson/mechdog/ee5271-{mechdog,follow}@.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start ee5271-follow@$USER
```

[Hiwonder 串口协议、步态及 MPU6050](https://wiki.hiwonder.com/projects/MechDog/en/latest/docs/4.Python_Programming_Projects.html) · [超声波模块规格](https://www.hiwonder.com/products/glowy-rgb-ultrasonic-sensor)
