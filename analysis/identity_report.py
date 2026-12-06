"""Render the completed two-walker batch for the course presentation."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from follow.identity_scene import METHODS, OUTFITS

COLORS = {"correct": "#d1eae1", "wrong": "#f2d5c4", "unconfirmed": "#e0e5e8"}


def report(batch):
    with (batch / "trials.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (batch / "summary.csv").open() as f:
        summary = list(csv.DictReader(f))
    pairs = {(r["scenario"], r["policy"]): r for r in rows}
    names = [f"swap-{outfit}-{side}" for outfit in OUTFITS for side in ("left", "right")]
    fig, ax = plt.subplots(figsize=(8.1, 5), constrained_layout=True)
    ax.set(xlim=(0, 3), ylim=(6, 0), xticks=[.5,1.5,2.5], xticklabels=METHODS,
           yticks=[i+.5 for i in range(6)], yticklabels=[name.removeprefix("swap-") for name in names])
    ax.tick_params(length=0, pad=8)
    ax.set_title("Two-person swap · identity after occlusion", loc="left", pad=15, weight="bold")
    for i,name in enumerate(names):
        for j,method in enumerate(METHODS):
            r = pairs[name,method]
            ax.add_patch(Rectangle((j,i), 1,1, color=COLORS[r["outcome"]], ec="white"))
            label = r["outcome"].capitalize()
            if r["delay_s"]:
                label += f' · {float(r["delay_s"]):.2f} s'
            ax.text(j+.5,i+.5,label,ha="center",va="center",color="#21373a")
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.savefig(batch/"outcomes.png",dpi=170)
    plt.close(fig)
    lines = ["# Two-person swap", "", f'Implementation `{(batch/"revision.txt").read_text().strip()}`. '
             "Seed 5271. Left and right denote the distractor's exit side. "
             "[Watch the same-shirt blind reveal](blind-reveal.mp4).", "",
             "![Outcomes and measured delays](outcomes.png)", "",
             "| Selector | Correct / 6 | Wrong / 6 | Unconfirmed / 6 | Mean correct delay | Mean HOLD_ID | Collision / 6 | Unsafe / 6 |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for r in summary:
        delay = f'{float(r["mean_correct_delay_s"]):.2f} s' if r["mean_correct_delay_s"] else "—"
        lines.append(f'| {r["method"]} | {r["correct"]} | {r["wrong"]} | {r["unconfirmed"]} | '
                     f'{delay} | {float(r["mean_hold_s"]):.2f} s | {r["collisions"]} | {r["unsafe"]} |')
    lines += ["", "| Clothing | Selector | Correct / wrong / unconfirmed (2 routes) |",
              "| --- | --- | --- |"]
    for outfit in OUTFITS:
        for method in METHODS:
            outcomes = [pairs[f"swap-{outfit}-{s}", method]["outcome"] for s in ("left","right")]
            counts = " / ".join(str(outcomes.count(k)) for k in ("correct","wrong","unconfirmed"))
            lines.append(f"| {outfit} | {method} | {counts} |")
    lines += ["", "| Route | Selector | Outcome | Delay | First A / B (sim s) | HOLD_ID | Evidence |",
              "| --- | --- | --- | ---: | --- | ---: | --- |"]
    for r in rows:
        folder = f'{r["scenario"]}-{r["policy"]}'
        delay = f'{float(r["delay_s"]):.2f} s' if r["delay_s"] else "—"
        lines.append(f'| {r["scenario"]} | {r["policy"]} | {r["outcome"]} | {delay} | '
                     f'{r["first_a_s"] or "—"} / {r["first_b_s"] or "—"} | {r["hold_s"]} s | '
                     f'[video]({folder}/demo.mp4) · [frames]({folder}/frames.csv) · [candidates]({folder}/candidates.jsonl) |')
    lines += ["", "A is the enrolled target. Three consecutive unambiguous FOLLOW frames confirm an identity. "
              "A confirmed B anywhere in the scoring window takes priority. Delay is measured from full screen removal "
              "to the first qualifying A frame and is reported only for correct runs. Unknown frames stay in the trial. "
                  "Safety is recorded over the whole run."]
    (batch/"report.md").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    report(Path(sys.argv[1]))
