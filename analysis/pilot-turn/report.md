# Phase A right-turn pilot

3 of 3 planned runs in this comparison.

| Scenario | M0 · Wait | M1 · Fixed scan | M2 · History | M2 − M0 (capped) | M2 − M1 (capped) |
| --- | --- | --- | --- | --- | --- |
| pilot-turn | Failed | Failed | Recovered · 10.80 s | -1.20 s | -1.20 s |

![Stable-follow delay per disturbance and policy](stable-delay.png)

| Policy | Maintained / recovered / failed | Successes / disturbances | Mean recovered delay | Mean capped delay | Collision / runs | Unsafe follow / runs |
| --- | --- | --- | --- | --- | --- | --- |
| M0 | 0 / 0 / 1 | 0/1 | — | 12.00 s | 0/1 | 0/1 |
| M1 | 0 / 0 / 1 | 0/1 | — | 12.00 s | 0/1 | 0/1 |
| M2 | 0 / 1 / 0 | 1/1 | 10.80 s | 10.80 s | 0/1 | 0/1 |

Delay starts at disturbance end and stops at the start of a 2 s qualifying FOLLOW interval. Capped means and paired differences assign 12 s to failed runs. A negative difference is a lower capped score for M2. Safety counts include the normal reference when present.

![Yaw command and ground-truth distance during the right-turn pilot](turn-motion.png)

Positive yaw turns left. The solid vertical line marks turn end, the dashed line the 12 s deadline, and the shaded band the qualifying distance. The score also requires a centred, correctly tracked person.
