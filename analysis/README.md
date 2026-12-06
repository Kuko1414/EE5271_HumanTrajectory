# EE5271 离线结果分析

在仓库根目录运行。uv 使用项目锁定的配置读取依赖，并为报告单独加载 Matplotlib 和 NumPy。正式报告使用六房教学楼批次的 15 条记录。[正式报告](../results/report.md)

| 输入 | 命令 | 输出 |
| --- | --- | --- |
| 原场地的右转试跑 M0、M1、M2 各一次 | `uv run --locked --with matplotlib==3.10.8 python -m analysis.report` | `analysis/pilot-turn/` 下的报告、恢复时间图和转向／距离曲线 |
| Feiyu 交付的正式批次 | `uv run --locked --with matplotlib==3.10.8 python -m analysis.report results/trials.csv` | 输入文件所在目录下的 `report.md` 和 `stable-delay.png`。可用 `-o` 指定其他目录。 |

试跑报告只比较三种策略均已运行的同一条右转路线。报告给出每个场景的状态、实测延迟、配对截断分数差及安全事件次数和分母。正式批次另列正常跟随时的误搜索次数和 FOLLOW 帧比例。图表使用仿真时间，录像播放速度和 CPU 推理耗时不参与恢复评分。[试跑报告](pilot-turn/report.md)

双人批次的目录中有 `trials.csv`、`summary.csv`、录像和身份选择日志。用 `uv run --locked --with matplotlib==3.10.8 python -m analysis.identity_report 批次目录` 重建报告与图表，用带 H.264 编码支持的系统 OpenCV 运行 `python3 -m analysis.identity_video 批次目录` 重建包含盲猜停顿和结果卡的三路视频。[双人批次](../results/identity/README.md)

## 原场地试跑讲稿

本节画面与时间仅对应原场地。课程演示初稿采用教学楼正式批次，并附有对应的讲者备注。[正式实验幻灯片](../presentation/EE5271-person-following.pptx)

**Slide 1 · How does the robot choose where to look?** 播放右转录像中画面时间 4.92–6.36 s 的片段。指给观众看检测框消失、机器人向右搜索、新框连续出现。约 35 秒。[带状态的相机录像](../demo/turn/demo.mp4)

> We use pretrained YOLOv5s to detect the person and SORT to associate boxes across frames. Our control decision starts when the track disappears. The robot stops moving forward. It can wait, scan left first, or use recent target bearings to choose its first turn. For the last policy, we combine the bearing in the image with wheel odometry, so the robot can account for its own rotation. Three consecutive observations on the same track confirm reacquisition.

**Slide 2 · Seeing the person again and following at the right distance** 展示右转指令与距离曲线。横轴零点是行人转向结束，指向 +10.80 s 的圆点和 +12 s 的截止线。约 40 秒。[转向与距离图](pilot-turn/turn-motion.png)

> Here all three policies see the same right-turn route. The fixed scan turns left and then reverses. The history-guided policy turns right immediately. It detects the person again 0.12 seconds after the scripted turn ends and returns to FOLLOW after 0.48 seconds. At that point the person is still 4.80 metres away. The robot first centres the target and then closes the gap. Its first stable two-second interval starts 10.80 seconds after turn end. This example explains one pilot run. The formal comparison will cover both turn directions and both occlusion durations.
