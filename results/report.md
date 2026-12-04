# Formal paired comparison

15 of 15 planned runs in this comparison.

| Scenario | M0 · Wait | M1 · Fixed scan | M2 · History | M2 − M0 (capped) | M2 − M1 (capped) |
| --- | --- | --- | --- | --- | --- |
| left | Failed | Recovered · 9.24 s | Recovered · 9.24 s | -2.76 s | +0.00 s |
| right | Failed | Failed | Recovered · 9.24 s | -2.76 s | -2.76 s |
| short | Recovered · 1.92 s | Recovered · 3.00 s | Recovered · 2.40 s | +0.48 s | -0.60 s |
| long | Recovered · 0.36 s | Failed | Recovered · 5.76 s | +5.40 s | -6.24 s |
| normal | 0 searches, 94.2% FOLLOW | 0 searches, 94.2% FOLLOW | 0 searches, 94.2% FOLLOW | — | — |

![Stable-follow delay per disturbance and policy](stable-delay.png)

| Policy | Maintained / recovered / failed | Successes / disturbances | Mean recovered delay | Mean capped delay | Collision / runs | Unsafe follow / runs |
| --- | --- | --- | --- | --- | --- | --- |
| M0 | 0 / 2 / 2 | 2/4 | 1.14 s | 6.57 s | 0/5 | 0/5 |
| M1 | 0 / 2 / 2 | 2/4 | 6.12 s | 9.06 s | 0/5 | 0/5 |
| M2 | 0 / 4 / 0 | 4/4 | 6.66 s | 6.66 s | 0/5 | 0/5 |

Delay starts at disturbance end and stops at the start of a 2 s qualifying FOLLOW interval. Capped means and paired differences assign 12 s to failed runs. A negative difference is a lower capped score for M2. Safety counts include the normal reference when present.
