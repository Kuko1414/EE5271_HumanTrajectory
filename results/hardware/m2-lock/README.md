# M2-lock 单人目标修复

开场只有一个 SORT 候选时，用原有三帧确认（跨度至少 0.20 s）锁定 ID，并从确认帧保存上下身颜色模板。正常跟随只取当前 ID。ID 缺失时把这一帧按丢失处理；等待期间原 ID 回来，仍要连续确认。进入 SEARCH 后，使用原有的衣着和方位评分比较候选，沿用 0.65 外观阈值和 0.10 区分阈值。只有重新进入 FOLLOW 才接纳候选 ID，保留首次的衣着模板。图像断档清空 SORT 后，用原模板重新认人。

## 相同起始目标的 15 次对照

两版共享同一份 YOLO/SORT 候选，四段录像全程计算检测。在每次出画前用已有躯干点指定同一个起始目标，分别重置两版的控制器。以下是**指定目标后**的结果。完全出画后新发的首箭头计入严格评分；出画时已显示并保留的箭头也计入显示方向。[逐次表](paired.csv) · [固定标注](../target-lock/points.csv)

| 场景与指标 | M2 最大框 | M2-lock |
| --- | ---: | ---: |
| 地下通道，目标离开后仍报 FOLLOW 的采样帧 | 83/83 | **0/83** |
| 地下通道，空窗中新箭头方向正确 | 0/5 | **5/5** |
| 卧室，目标离开后仍报 FOLLOW 的采样帧 | 49/451 | **0/451** |
| 卧室，出画前的检查点仍跟对人 | 5/7 | **5/7** |
| 卧室，空窗中新箭头方向正确 | 2/7 | **4/7** |
| 卧室，实际显示的首方向正确 | 4/7 | **6/7** |
| KTH，重新入画后约 1.2 s 的检查点跟对本人 | 2/3 | **2/3** |
| KTH，空窗中新箭头正确 / 实际显示方向正确 | 2/3，3/3 | **2/3，3/3** |

地下通道第一段，原版在目标离开时改选了还在画面里的另一人。新版在源视频 36.84 s 给出左箭头。[并排视频（本地实验目录）](../../../runs/video-only/m2-lock/passage-comparison.mp4)

**挂衣反例仍存在。** 75 秒卧室录像的第三次，42.84 s 原 ID 24 的框已经落在挂衣上。新版在 43.20 s 指右，人实际向左离开。固定 ID 能阻止其他编号接管，对同一编号内部的漂移帮助有限。KTH 三次回归检查中有一次仍在等待。以上录像也用于早期诊断，不能据此估算对新场景的泛化准确率。

## Jetson 影子验收

在独立、本机 ROS 域启动实际视觉服务和帧客户端，采用 `MECHDOG_POLICY=M2-lock` 和影子话题 `/follow/cmd_vel`。实时 USB 相机转入 120 帧；无狗端测距，出现 WAIT_RANGE，影子输出全部为零。再按原有到达间隔重放历史真人片前 35 秒的图像、偏航和距离，收到 34 条 FOLLOW 决策、373 条影子速度消息。验收域的实体 `/cmd_vel` 发布者与订阅者均为 0，现场域观察到的实体速度发布者为 0。

另用 KTH 整段录像直接调用板上的 `/follow_frame`。开场自动锁定，247 个采样帧中 107 个 FOLLOW，确认过的 ID 依次为 1、3、5、7。首箭头为 4.32 s 左、13.80 s 右、21.36 s 左。本机视频入口最后一支为 21.24 s：相同的名义时间由 OpenCV 与 ROS 时间戳转为浮点秒后，21.24 减 20.88 分别略高于和略低于 0.36 s，触发时间相差一帧。配对表统一使用本机回放时钟。

## 复跑

在项目视觉环境的仓库根目录运行。单人开场的完整视频使用第一条命令；配对复现使用第二条命令。其余场景名与原片路径见[上一轮对照](../target-lock/README.md#复跑)。

```bash
export PYTHONPATH="$PWD/.runtime/tracker"
out=runs/video-only/m2-lock
mkdir -p "$out"
python3 -m follow.video /srv/16t/spark/EE5271/person15_walking_d1_uncomp.avi \
  "$out/kth-auto" --policy M2-lock --truth results/hardware/public-videos/kth-truth.csv
python3 -m analysis.target_lock_replay /srv/16t/spark/EE5271/passageway1-c0.avi \
  results/hardware/target-lock/points.csv hall "$out/hall.csv" --methods largest M2-lock \
  --comparison "$out/passage-comparison.mp4"
```
