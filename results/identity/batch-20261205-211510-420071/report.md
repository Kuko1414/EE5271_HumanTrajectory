# Two-person swap

Implementation `a74dd6dee7992192745084e1d10810c795fae194`. Seed 5271. Left and right denote the distractor's exit side. [Watch the same-shirt blind reveal](blind-reveal.mp4).

![Outcomes and measured delays](outcomes.png)

| Selector | Correct / 6 | Wrong / 6 | Unconfirmed / 6 | Mean correct delay | Mean HOLD_ID | Collision / 6 | Unsafe / 6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| largest | 0 | 6 | 0 | — | 0.00 s | 0 | 0 |
| shirt | 2 | 4 | 0 | 0.36 s | 5.04 s | 0 | 0 |
| shirt-pants | 4 | 2 | 0 | 0.36 s | 4.40 s | 0 | 0 |

| Clothing | Selector | Correct / wrong / unconfirmed (2 routes) |
| --- | --- | --- |
| different | largest | 0 / 2 / 0 |
| different | shirt | 2 / 0 / 0 |
| different | shirt-pants | 2 / 0 / 0 |
| same-shirt | largest | 0 / 2 / 0 |
| same-shirt | shirt | 0 / 2 / 0 |
| same-shirt | shirt-pants | 2 / 0 / 0 |
| identical | largest | 0 / 2 / 0 |
| identical | shirt | 0 / 2 / 0 |
| identical | shirt-pants | 0 / 2 / 0 |

| Route | Selector | Outcome | Delay | First A / B (sim s) | HOLD_ID | Evidence |
| --- | --- | --- | ---: | --- | ---: | --- |
| swap-different-left | largest | wrong | — | — / 4.8 | 0.0 s | [video](swap-different-left-largest/demo.mp4) · [frames](swap-different-left-largest/frames.csv) · [candidates](swap-different-left-largest/candidates.jsonl) |
| swap-different-left | shirt | correct | 0.36 s | 5.76 / — | 0.96 s | [video](swap-different-left-shirt/demo.mp4) · [frames](swap-different-left-shirt/frames.csv) · [candidates](swap-different-left-shirt/candidates.jsonl) |
| swap-different-left | shirt-pants | correct | 0.36 s | 5.76 / — | 0.96 s | [video](swap-different-left-shirt-pants/demo.mp4) · [frames](swap-different-left-shirt-pants/frames.csv) · [candidates](swap-different-left-shirt-pants/candidates.jsonl) |
| swap-different-right | largest | wrong | — | — / 4.8 | 0.0 s | [video](swap-different-right-largest/demo.mp4) · [frames](swap-different-right-largest/frames.csv) · [candidates](swap-different-right-largest/candidates.jsonl) |
| swap-different-right | shirt | correct | 0.36 s | 5.76 / — | 0.96 s | [video](swap-different-right-shirt/demo.mp4) · [frames](swap-different-right-shirt/frames.csv) · [candidates](swap-different-right-shirt/candidates.jsonl) |
| swap-different-right | shirt-pants | correct | 0.36 s | 5.76 / — | 0.96 s | [video](swap-different-right-shirt-pants/demo.mp4) · [frames](swap-different-right-shirt-pants/frames.csv) · [candidates](swap-different-right-shirt-pants/candidates.jsonl) |
| swap-same-shirt-left | largest | wrong | — | — / 4.8 | 0.0 s | [video](swap-same-shirt-left-largest/demo.mp4) · [frames](swap-same-shirt-left-largest/frames.csv) · [candidates](swap-same-shirt-left-largest/candidates.jsonl) |
| swap-same-shirt-left | shirt | wrong | — | — / 4.8 | 11.16 s | [video](swap-same-shirt-left-shirt/demo.mp4) · [frames](swap-same-shirt-left-shirt/frames.csv) · [candidates](swap-same-shirt-left-shirt/candidates.jsonl) |
| swap-same-shirt-left | shirt-pants | correct | 0.36 s | 5.76 / — | 1.32 s | [video](swap-same-shirt-left-shirt-pants/demo.mp4) · [frames](swap-same-shirt-left-shirt-pants/frames.csv) · [candidates](swap-same-shirt-left-shirt-pants/candidates.jsonl) |
| swap-same-shirt-right | largest | wrong | — | — / 4.8 | 0.0 s | [video](swap-same-shirt-right-largest/demo.mp4) · [frames](swap-same-shirt-right-largest/frames.csv) · [candidates](swap-same-shirt-right-largest/candidates.jsonl) |
| swap-same-shirt-right | shirt | wrong | — | 13.44 / 4.8 | 7.2 s | [video](swap-same-shirt-right-shirt/demo.mp4) · [frames](swap-same-shirt-right-shirt/frames.csv) · [candidates](swap-same-shirt-right-shirt/candidates.jsonl) |
| swap-same-shirt-right | shirt-pants | correct | 0.36 s | 5.76 / — | 1.08 s | [video](swap-same-shirt-right-shirt-pants/demo.mp4) · [frames](swap-same-shirt-right-shirt-pants/frames.csv) · [candidates](swap-same-shirt-right-shirt-pants/candidates.jsonl) |
| swap-identical-left | largest | wrong | — | — / 4.68 | 0.0 s | [video](swap-identical-left-largest/demo.mp4) · [frames](swap-identical-left-largest/frames.csv) · [candidates](swap-identical-left-largest/candidates.jsonl) |
| swap-identical-left | shirt | wrong | — | — / 4.68 | 3.48 s | [video](swap-identical-left-shirt/demo.mp4) · [frames](swap-identical-left-shirt/frames.csv) · [candidates](swap-identical-left-shirt/candidates.jsonl) |
| swap-identical-left | shirt-pants | wrong | — | — / 4.68 | 12.0 s | [video](swap-identical-left-shirt-pants/demo.mp4) · [frames](swap-identical-left-shirt-pants/frames.csv) · [candidates](swap-identical-left-shirt-pants/candidates.jsonl) |
| swap-identical-right | largest | wrong | — | — / 4.68 | 0.0 s | [video](swap-identical-right-largest/demo.mp4) · [frames](swap-identical-right-largest/frames.csv) · [candidates](swap-identical-right-largest/candidates.jsonl) |
| swap-identical-right | shirt | wrong | — | — / 4.68 | 6.48 s | [video](swap-identical-right-shirt/demo.mp4) · [frames](swap-identical-right-shirt/frames.csv) · [candidates](swap-identical-right-shirt/candidates.jsonl) |
| swap-identical-right | shirt-pants | wrong | — | — / 4.68 | 10.08 s | [video](swap-identical-right-shirt-pants/demo.mp4) · [frames](swap-identical-right-shirt-pants/frames.csv) · [candidates](swap-identical-right-shirt-pants/candidates.jsonl) |

A is the enrolled target. Three consecutive unambiguous FOLLOW frames confirm an identity. A confirmed B anywhere in the scoring window takes priority. Delay is measured from full screen removal to the first qualifying A frame and is reported only for correct runs. Unknown frames stay in the trial. Safety is recorded over the whole run.
