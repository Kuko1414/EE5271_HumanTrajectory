# Bearing ablation

Implementation `1c694c0ecd540bfdb8a43b7d0e0759772d8de763`. Seed **5271**. Six pairs use eight new runs and four archived M2 runs. Times are simulated seconds.

| Route | Policy | First scan | Reversed | Outcome | Delay (s) | Capped (s) | Collision | Unsafe | Wrong follow | Evidence |
| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |
| left | M2-last | left | no | recovered | 9.24 | 9.24 | 0 | 0 | 0 | [frames](left-M2-last/frames.csv) · [video](left-M2-last/demo.mp4) |
| left | M2 | left | no | recovered | 9.24 | 9.24 | 0 | 0 | 0 | [archive](../../matrix-20261204-160531-299198.zip) |
| right | M2-last | right | no | recovered | 9.24 | 9.24 | 0 | 0 | 0 | [frames](right-M2-last/frames.csv) · [video](right-M2-last/demo.mp4) |
| right | M2 | right | no | recovered | 9.24 | 9.24 | 0 | 0 | 0 | [archive](../../matrix-20261204-160531-299198.zip) |
| short | M2-last | right | no | recovered | 2.40 | 2.40 | 0 | 0 | 0 | [frames](short-M2-last/frames.csv) · [video](short-M2-last/demo.mp4) |
| short | M2 | right | no | recovered | 2.40 | 2.40 | 0 | 0 | 0 | [archive](../../matrix-20261204-160531-299198.zip) |
| long | M2-last | right | yes | recovered | 5.76 | 5.76 | 0 | 0 | 0 | [frames](long-M2-last/frames.csv) · [video](long-M2-last/demo.mp4) |
| long | M2 | right | yes | recovered | 5.76 | 5.76 | 0 | 0 | 0 | [archive](../../matrix-20261204-160531-299198.zip) |
| cross-right | M2-last | left | yes | failed | — | 12.00 | 0 | 0 | 1 | [frames](cross-right-M2-last/frames.csv) · [video](cross-right-M2-last/demo.mp4) |
| cross-right | M2 | right | no | failed | — | 12.00 | 0 | 0 | 1 | [frames](cross-right-M2/frames.csv) · [video](cross-right-M2/demo.mp4) |
| cross-left | M2-last | right | yes | recovered | 6.96 | 6.96 | 0 | 0 | 0 | [frames](cross-left-M2-last/frames.csv) · [video](cross-left-M2-last/demo.mp4) |
| cross-left | M2 | left | no | recovered | 0.36 | 0.36 | 0 | 0 | 0 | [frames](cross-left-M2/frames.csv) · [video](cross-left-M2/demo.mp4) |

First scan is the first SEARCH command after the disturbance starts. Reversal is a change of scan direction within that loss episode. A failed run has no measured delay and receives 12 s only in the capped score. Archive members use the route-policy directory names.
