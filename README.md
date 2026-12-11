# EE5271 · 短时丢失目标后的行人跟随

一台差速机器人用 RGB 相机跟随一名行人。行人转出画面或被挡板遮住后，机器人停止前进。课程实验比较三种恢复策略，观察哪一种能更快回到正确的跟随距离，同时记录碰撞和过近跟随。

六房教学楼正式实验共 15 次。四个扰动中，M2 历史选向恢复 4/4，M0 等待和 M1 固定扫描分别恢复 2/4。两种遮挡中等待恢复最快。英文幻灯片内嵌正式右转 M2、长遮挡 M0 的复跑录像及双人讲者备注。[正式报告与图表](results/report.md) · [课堂演示初稿](presentation/EE5271-person-following.pptx)

补充实验用 `M2-last` 单独移除方位趋势外推，并新增向左、向右横穿挡板的镜像路线。在本机运行 `EE5271_SIM_IMAGE=ee5271-course:phase-b-review .venv/bin/python -m follow.ablation` 可得到八次新试验与四条已归档 M2 记录组成的六组配对。单次运行仍可使用 `./scripts/run cross-right M2-last`。[校准、配对结果与录像](results/ablation/README.md)

双人换位挑战复用同一 YOLO 权重，让 A、B 在挡板后交叉，B 先出现。三种选人规则在三种衣着和两个方向上共跑 18 次。最大框跟对 0/6，仅看上衣跟对 2/6，结合上衣和裤子跟对 4/6。可用 `EE5271_SIM_IMAGE=ee5271-course:phase-b-review .venv/bin/python -m follow.identity_batch` 复现，单次入口为 `./scripts/run swap-same-shirt-left shirt-pants`。[双人报告与盲猜视频](results/identity/README.md)

真机的 Jetson Orin Nano Super 已接入 iC700 USB 摄像头。ROS 2 Humble 发布 `/camera/image_raw`、`/camera/camera_info`，局域网预览可订阅 `/camera/image_raw/compressed`。[相机启动、订阅和部署](jetson/camera/README.md)

MechDog 串口桥订阅 `/cmd_vel`，发布前向超声波、板载姿态及电压。QMI8658 提供相对偏航，`/mechdog/rpy` 的 z 分量为弧度。当前 Jetson 实拍配置使用 M2 和锁定的影子输出。只有 FOLLOW 可发非零执行速度，丢失后记录首个 SEARCH 的预测方向。12 月 10 日首条机位试拍已写盘，正式地面场次待拍。[真机话题与偏航验收](jetson/mechdog/README.md) · [试拍数据与十条实拍流程](jetson/field/README.md)

只测首个预测箭头时，可在电脑上直接输入固定相机视频。YOLO/SORT 和 M2 按视频时间运行，输出带箭头的录像与逐帧记录。首段真人录像中三次出画的方向依次为右、左、右，首预测只答对中间一次。[视频测试命令与逐次结果](jetson/field/README.md#固定相机视频的首方向)

单目标视觉可选 `M2-lock`。正常跟随优先保留已确认 ID；丢失进入搜索后，按衣着与方位选候选并重新确认。视频回放使用 `--policy M2-lock`，Jetson 的影子视觉使用运行名 `M2-lock`。[15 组配对结果、并排视频和复跑命令](results/hardware/m2-lock/README.md)

## 实验地图

五个场景共用一层 18 × 16 m 的教学楼。西入口通向东西主走廊。北侧为档案室、设计工作室和阅览室，南侧为储藏室、工坊和研讨室。东西两处横向通道和房间侧门形成回路。桌椅、置物架、隔墙和移动挡板都参与碰撞统计。

机器人从 (0, 0) 出发，行人从 (2.65, 0) 沿 +x 行走。正式转向路线在 x = 3.082 m 处分岔，左转穿门进入工作室，右转穿门进入工坊，各横移 3.57 m 后沿 +x 继续行走。直行和遮挡试次共用主走廊；遮挡时实体挡板从北侧停放位 (1.6, 5) 切换到 (1.6, 0)。东侧通道可供通行，本轮正式路线集中在西侧交叉口。

![教学楼平面图、六个房间、门洞、行人路线和挡板位置](sim/maps/follow-floorplan.png)

解压地图包后，在 Webots R2025a 中打开包内的 `sim/worlds/follow.wbt` 即可查看场地。包内含行人模型、地板纹理和场地几何。在项目中执行下节命令可启动行人路线和机器人跟随控制。[独立地图包](sim/maps/follow-world.zip) · [Webots 场地实景](sim/maps/follow-hall.jpg)

## 运行

在项目根目录执行。宿主机使用 uv 管理批量运行环境 `.venv/`。仿真使用 amd64 Docker 镜像中的 ROS 2 Humble、Webots R2025a 和系统 Python 3.10。第一次使用或从旧镜像升级时执行以下命令。Apple Silicon Mac 使用 Docker Desktop。

```bash
uv sync --locked
docker build --platform linux/amd64 -t tmp-user-ros-lab:humble-r2025a - < Dockerfile
./scripts/setup
./scripts/run pilot M2
```

`setup` 从 `.env.example` 初始化缺失的 `.env`，下载场景和 SORT，使用同一份 `uv.lock` 同步容器专用的 `.runtime/venv/`，并编译 ROS 接口。仿真环境通过系统 Python 使用镜像中的 OpenCV、NumPy、SciPy 和 ROS 绑定。

同一工作站上如有多个课程镜像，可在执行 setup 和 run 前以 `export EE5271_SIM_IMAGE=你的镜像标签` 选择带 uv 的版本。离线重建正式报告的命令见[分析说明](analysis/README.md)。

修改根目录的 `.env` 即可调整模型和跟随参数，下次运行生效。`MODEL_PATH` 支持绝对路径和相对项目根目录的路径。仿真读取容器内可见的文件。`MODEL_INPUT_SIZE` 对应 ONNX 的正方形输入尺寸。检测、SORT 和评分共用 `follow/config.py`，按当前 Python 进程的环境变量、本机 `.env`、仓库 `.env.example` 的顺序取值。模板中的参数对应入库实验。

默认使用无窗口 Webots。每次启动创建一个临时容器，复用本机的 `tmp-user-ros-lab:humble-r2025a` 镜像。完成后，终端输出单次结果，`runs/<时间>-pilot-M2/` 下包含带框和状态的 `demo.mp4`、逐帧记录 `frames.csv` 和单次得分 `result.json`。在状态栏中，`v` 表示前进速度，`w` 表示角速度，`track -1` 表示当前帧没有关联到目标。视频按仿真时间播放。

```bash
./scripts/run pilot-turn M1     # 右转试跑，固定向左开始搜索
./scripts/run short M0 0        # 单次短遮挡，关闭录像
uv run --locked python -m follow.batch  # 按固定配置运行全部 15 次
```

批量入口每次新建 `runs/matrix-<时间>/`，按场景和策略保存单次日志。`trials.csv` 给出逐次结果，`summary.csv` 按策略汇总。正式运行前在独立试跑场景 `pilot`（遮挡 1.44 s）和 `pilot-turn`（转向 2.28 s）上确定参数。下面两段录像可直接用于准备课堂演示。

- [教学楼主走廊遮挡试跑](demo/wing/occlusion/demo.mp4)
- [教学楼右转进入工坊试跑](demo/wing/turn/demo.mp4)

## 三种策略与五个配对场景

| 策略 | 丢失后的行为 |
| --- | --- |
| M0 等待 | 停在原位，等待目标回到画面。 |
| M1 固定搜索 | 等待 0.36 s 后向左扫描，到达转角上限后反向扫描。 |
| M2 历史引导 | 用最近六次目标方位、轮编码器偏航和短时方位变化估计首次搜索方向。反扫规则、转速和预算与 M1 相同。 |

搜索的角速度为 0.55 rad/s，两侧上限各约 0.88 rad，丢失满 8 s 后停止搜索。重新进入 FOLLOW 需要同一条轨迹连续出现三帧且跨度至少 0.2 s。重新入画后允许获得新的 SORT ID。丢失、确认、搜索和超时期间前进速度均为零。正常跟随按框中心和框高控制，线速度上限 0.22 m/s，前方激光距离小于 0.38 m 时停止前进。

| 正式场景 | 固定扰动 |
| --- | --- |
| `left`、`right` | 对称的 90° 转向，横走 2.04 s 后转回原航向。 |
| `short`、`long` | 实体挡板进入视线，分别停留 0.84 s、2.40 s，然后移开。 |
| `normal` | 全程直行，用于观察误搜索和稳定跟随。 |

每组从同一初始位姿和同一随机种子 5271 启动。扰动于仿真时刻 3.60 s 开始，结束后继续记录 15 s。正常步速 0.12 m/s，转向段横向步速 1.75 m/s，转向后的步速为 0.05 m/s。五个配置各跑三种策略，共 15 次。原 proposal 中额外的路线、遮挡位置和正常跟随预设已从本轮矩阵移除。实验限定单行人和短时恢复。

## 如何评分

- **恢复。** 扰动前须已正确跟随。扰动结束后 12 s 内开始一段连续 2 s 的正确 FOLLOW，框中心偏差不超过图像宽度的 20%，真值距离在 2.65 ± 0.50 m 内。评估器用行人真值框与跟踪框的 IoU ≥ 0.25 判断目标。发生碰撞或跟错目标的扰动试次计为失败。
- **时间。** 从脚本规定的扰动结束时刻，计到第一段合格区间的起点。四个扰动分别记为持续跟踪、丢失后恢复或失败。汇总给出恢复次数、保持或恢复的比例、成功恢复的平均延迟，以及失败按 12 s 计的截断均值。全部四个扰动都计入分母。
- **碰撞和过近跟随。** 每个物理步记录机器人与行人、挡板或场地固定设施（墙、隔板、工作台）的接触。处于 FOLLOW 时，机器人与行人中心的水平距离小于 0.85 m 计为过近。两项发生率分别以每策略全部五次试验为分母。正常场景另报进入 SEARCH 的次数和处于 FOLLOW 的帧比例。
- **实际可见性。** 逐帧保存 YOLO 是否检出行人、当前 SORT ID、状态、速度、距离与推理耗时。单次结果分别列出最长连续漏检时长和最长跟踪中断时长，便于与脚本设置的遮挡时长对照。

## 实现与分工

| 入口 | 用途 |
| --- | --- |
| `follow/recovery.py` | 三种待比较的策略、确认和停止条件 |
| `.env.example`、`follow/config.py`、`follow/scenarios.py` | 配置模板、共享设置、配对路线和独立试跑 |
| `follow/perception.py`、`follow/node.py` | 运行 YOLO 和 SORT，提供 ROS 2 决策服务 |
| `sim/worlds/follow.wbt`、`sim/controllers/trial/trial.py` | Webots 场景、实体挡板、行人动作、轮速执行与录像 |
| `follow/score.py`、`follow/batch.py` | 单次评分与配对实验汇总 |

Webots 每 40 ms 推进一步，每 120 ms 采集一张 320 × 320 图像。ROS 2 的 `/follow_frame` 服务接收带仿真时间的图像、轮编码器偏航及前向激光读数，返回速度、状态及跟踪框。Webots 等待当前帧的决策后再继续仿真。行人位置、识别 ID、碰撞与挡板时序仅由场景和评估程序读取。

Yilin Wang 负责本地 YOLO/SORT、跟随速度、恢复策略和实验分析。Feiyu Chen 负责 Webots 场景、传感器、轮速执行、实验运行和录像。两人通过 ROS 2 的 `/follow_frame` 服务交接图像、传感器读数和速度命令。[阶段计划与分工](process.md)

## 复用组件

- **YOLOv5s v6.0**。单独下载 Ultralytics 的 COCO 预训练 ONNX，仅取 person 类，固定置信度 0.15、NMS IoU 0.45。为适配镜像自带的 OpenCV 4.5.4，使用 onnxsim 0.4.36 将官方模型固定为 1 × 3 × 160 × 160 输入。生成的模型随项目放在 `models/`，使用原预训练参数。可用 `python -m onnxsim yolov5s.onnx yolov5s-v6-160.onnx --overwrite-input-shape 1,3,160,160` 重现转换。[官方 v6.0 权重](https://github.com/ultralytics/yolov5/releases/download/v6.0/yolov5s.onnx)
- **SORT**。固定 Alex Bewley 的提交 `2236dff` 和 FilterPy 1.4.5，使用原 Kalman 更新与 IoU 匹配。安装时裁去 MOT 演示和可视化导入。三个策略共享 `max_age=3`、`min_hits=1`、关联 IoU 0.25。[SORT 源码](https://github.com/abewley/sort/tree/2236dff5019565958b84df7d871d41cc1db58ac7)
- **Webots R2025a 与 ROS 2 Humble**。使用 Cyberbotics 的 Pedestrian 模型和木地板纹理。项目脚本控制步态、路线与遮挡。proposal 引用的三节点工程作为架构参考，当前实现采用官方 Webots Python 控制器接口。[Webots 行人模型](https://github.com/cyberbotics/webots/blob/R2025a/projects/humans/pedestrian/protos/Pedestrian.proto) · [参考项目 5cdbac2](https://github.com/AbdulqadeerTHD/Object-Following-with-Behavior-Tree-ML-Tracking/tree/5cdbac2acb984e7d0dea8295a5e7fedc7660f4b5)
