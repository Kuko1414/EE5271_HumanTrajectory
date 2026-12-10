# MechDog 实拍与评分

在 Jetson 的 `~/ee5271-hardware` 运行下列命令。操作者负责底盘，摄影兼场记者负责固定手机全景，第三人走位。手机从侧面拍全人、狗与有刻度的地面；机载相机的左右以狗朝向为准。每条开头、结尾各举手一次，便于同步和检查两段录像的时钟漂移。开机时静置约 2 秒让 QMI8658 采零。

## 已有试拍

12 月 10 日第一条锁定试拍在本机和 Jetson 均存于 `runs/field/pilot/20261210-154144-358236-locked-frontal/`。原始 bag 时长 99.38 s，有 1,958 帧 640×480 图像，从采集到记录的时延中位数为 42.5 ms。2,485 条决策均为 WAIT_RANGE，95 条已发布步态全部为 0，95 条使能状态全部为 false。未收到偏航和净距。直接串口查询三种遥测各两次，收到 0 字节。离线每秒抽一帧，99 帧均无 person 检出，中段取景为床铺，线缆横过镜头。该条用于验收录像链和诊断机位。正式场次仍为 0/10。

## 机位和标定

1. 装壳后固定相机，取景覆盖全身和地面线，移开镜头前线缆。全景中用卷尺标出人、狗中心投影及 1 m 行走路线。手机段拍到实际脚步、底盘首次移动和完全停止。
2. 锁定底盘，运行 `./jetson/field/run overlay --live` 后可在 ROS 图像查看器选择 `/follow/preview/compressed`。同时核对偏航、前向净距和 FOLLOW；片中下栏显示锁定状态、串口步态和源图的相对采集时间。
3. 在相机正前方放置水平标记，记录标记间距、像素间距和镜头到标记平面的垂距。再让人站在 2.65 m 处录一段静止的全身 FOLLOW，导出后代入实测值，时间单位为秒。将打印的两个参数写到 **Jetson** 项目根目录的 `.env` 并重启视觉服务。十条正式场次沿用同一机位、模型和参数。

```bash
./jetson/field/run capture pilot calibration --seconds 30
./jetson/field/run overlay "$TAKE"
./jetson/field/run calibrate "$TAKE/decisions.csv" --distance "$D" --separation "$M" --pixels "$PX" --start "$FROM" --end "$TO"
```

## 十条正式场记

| 编号 | 现场动作 |
| --- | --- |
| T01、T06 | 正常跟随。中央起步，目标直行约 1 m 后停住，保持全景拍摄。 |
| T02、T10 / T04、T08 | 从狗视角向左 / 右走出画面，画外停留，再回到中央。 |
| T05、T07 / T03、T09 | 先沿左 / 右方向横走，再进入挡板后，从实际穿行侧出现。布置时让最后框位置和横走趋势可辨。 |

每次先拍中央稳定跟随和举手，再做一次指定扰动。丢失后硬件只显示第一条 SEARCH 决策的方向箭头，锁存到再次 FOLLOW 或 TIMEOUT；等待传感器时箭头隐藏。只有 FOLLOW 可输出非零执行速度，离开 FOLLOW 后发零。全景用于核对狗是否实际停稳。上地试验的现场操作员按[串口桥说明](../mechdog/README.md)验收停车、净距门限和短步态，准备好后才开放运动。

```bash
./jetson/field/run score init                         # 每批一次
./jetson/field/run capture formal T01 --seconds 40     # 按 T01 到 T10 的数字顺序拍摄
./jetson/field/run overlay runs/field/formal/T01
```

`capture` 打印本条目录。正式编号只用一次，保留中止或故障原片；补拍用 `capture pickup 名称`。`overlay` 输出 `onboard.mp4` 和 `decisions.csv`，决策框对应原始采集戳。日志分别保留算法请求、影子或实际 Twist、串口步态与各自时戳。串口步态记录的是发送值；实际移动、停距和接触由全景判读。

## 独立标注、计分和剪片

摄影者先只看固定全景，在 `runs/field/ground-truth.csv` 标明现场结果，保存后再看箭头。把手机原片放入 `runs/field/` 下，`wide_file` 写相对此目录的路径。首个举手同步帧的手机秒数填 `phone_sync_s`，机载回放同一帧下栏的 **frame** 秒数填 `camera_sync_s`。没有拍到同步动作的条目标出原因，保留该场编号。

- 正常跟随的 `start_s/end_s` 为全景中的行走起止；`band_start_s/band_end_s` 取行走期间距离持续位于 2.15–3.15 m 的各区间，未进入填空。多个区间的起点、终点分别以竖线隔开，评分器取与连续居中 FOLLOW 重叠最长的一段。记录人与狗实际位移、目标停步后狗继续移动的距离，单位为米。两者确有位移、连续居中 FOLLOW 至少 2 s（中心偏差 ≤128 px），且无接触或过近，计稳定。
- 出画记录目标消失侧，遮挡记录实际再出现侧，`side` 填 LEFT 或 RIGHT。`start_s/end_s` 是目标最后可见到重新可见的手机秒数。只取该窗口内首次有效 SEARCH 的正负号。预测延迟使用同一丢失事件首条 WAIT 到首次方向的采集戳。故障等待单列，无法产生预测时记录原因。
- 正常结束填 `completed`；现场中止填 `aborted`，传感器故障填 `sensor_fault`。未开展填 `pending`。碰撞接触、FOLLOW 时人与狗中心距离低于 0.85 m 分别在 `contact/unsafe` 填 1 或 0；无法判断留空并写原因。最终八条方向场次均进入分母。报告同时给出正确、错误、无预测、故障和中止的逐条结果。尚有待拍时只报进度。

```bash
./jetson/field/run score report
./jetson/field/run sync "$PHONE" "$TAKE/onboard.mp4" "$TAKE/paired.mp4" --phone-mark "$P" --onboard-mark "$V"
```

合屏时 `V` 用机载**播放器时间**。输出为 1920×1080、30 fps、H.264 的无声双画面，供两位讲者配音。正式视频中至少保留一次正常移动到停稳、一次完整丢失到首方向，以及仿真三策略比较。片尾列出实测分母、失败原因和真机尚未验证的行为。录像、姓名以外的现场信息与人工标注默认只留在已由 Git 忽略的 `runs/`。
