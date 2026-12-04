"""Render the EE5271 paired comparison from completed trial scores."""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from follow.scenarios import FORMAL
from follow.settings import DESIRED_RANGE, POLICIES, ROOT


PILOT_DIRS = [ROOT / "demo" / d for d in ("turn-M0", "turn-M1", "turn")]
POLICY_LABELS = ("M0 · Wait", "M1 · Fixed scan", "M2 · History")
COLORS = ("#596775", "#bc612b", "#087e82")


def read_trials(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for field in ("delay_s", "capped_delay_s"):
            row[field] = float(row[field]) if row[field] else None
        for field in ("collision", "unsafe"):
            row[field] = row[field] == "True"
    return rows


def delay_label(value):
    return "—" if value is None else f"{value:.2f} s"


def delay_chart(paired, events, title, output):
    values = np.full((len(events), len(POLICIES)), np.nan)
    labels = []
    for i, name in enumerate(events):
        for j, policy in enumerate(POLICIES):
            row = paired.get((name, policy))
            label = "No run"
            if row:
                label = row["outcome"].capitalize()
                if row["delay_s"] is not None:
                    values[i, j] = row["delay_s"]
                    label += "\n" + delay_label(row["delay_s"])
            labels.append((i, j, label))
    fig, ax = plt.subplots(figsize=(8, 2.2 + 0.65 * len(events)), constrained_layout=True)
    colors = plt.get_cmap("Blues").copy()
    colors.set_bad("#e9eced")
    grid = ax.imshow(values, cmap=colors, vmin=0, vmax=12, aspect="auto")
    for i, j, label in labels:
        ax.text(j, i, label, ha="center", va="center",
                color="white" if values[i, j] > 7 else "#182735")
    ax.set(xticks=range(len(POLICIES)), xticklabels=POLICY_LABELS,
           yticks=range(len(events)), yticklabels=events)
    ax.set_title(f"{title} · stable-follow delay", loc="left", pad=14, weight="bold")
    fig.colorbar(grid, ax=ax, label="Simulated seconds", ticks=[0, 3, 6, 9, 12])
    fig.savefig(output, dpi=180)
    plt.close(fig)


def pilot_motion(output):
    fig, (turn, distance) = plt.subplots(2, sharex=True, figsize=(8, 5), constrained_layout=True)
    for folder, label, color in zip(PILOT_DIRS, POLICY_LABELS, COLORS):
        score = json.loads((folder / "result.json").read_text())
        with (folder / "frames.csv").open(newline="") as stream:
            frames = list(csv.DictReader(stream))
        t = [float(r["t"]) - score["disturbance_end_s"] for r in frames]
        turn.step(t, [float(r["w"]) for r in frames], where="post", color=color, label=label)
        ranges = [float(r["range_m"]) for r in frames]
        distance.plot(t, ranges, color=color)
        if score["delay_s"] is not None:
            delay = score["delay_s"]
            point = (delay, np.interp(delay, t, ranges))
            distance.plot(*point, "o", color=color, ms=5)
            distance.annotate(f'{score["policy"]} qualifies\n+{delay:.2f} s', xy=point,
                              xytext=(-12, -14), textcoords="offset points", ha="right", va="top")
    distance.axhspan(DESIRED_RANGE - 0.5, DESIRED_RANGE + 0.5, color="#d4e8d8", zorder=0)
    for ax in (turn, distance):
        ax.axvline(0, color="#666666", lw=1)
        ax.axvline(12, color="#666666", lw=1, ls="--")
        ax.spines[["right", "top"]].set_visible(False)
    turn.set_title("Right-turn pilot · search direction and following distance", loc="left", weight="bold")
    turn.set_ylabel("Yaw command (rad/s)")
    turn.legend(ncol=3, loc="upper right", fontsize=9)
    distance.text(12.2, 0.70, "12 s deadline", transform=distance.get_xaxis_transform(), fontsize=9)
    distance.set(ylabel="Person distance (m)", xlabel="Seconds from the end of the scripted turn")
    fig.savefig(output, dpi=180)
    plt.close(fig)


def write_report(rows, scenarios, title, output):
    output.mkdir(parents=True, exist_ok=True)
    paired = {(r["scenario"], r["policy"]): r for r in rows}
    events = [name for name in scenarios if name != "normal"]
    delay_chart(paired, events, title, output / "stable-delay.png")
    lines = [f"# {title}", "", f"{len(rows)} of {len(scenarios) * len(POLICIES)} planned runs in this comparison.",
             "", "| Scenario | " + " | ".join(POLICY_LABELS) + " | M2 − M0 (capped) | M2 − M1 (capped) |",
             "| --- | --- | --- | --- | --- | --- |"]
    for name in scenarios:
        cells = []
        for policy in POLICIES:
            r = paired.get((name, policy))
            if r is None:
                cell = "No run"
            elif r["outcome"] == "reference":
                cell = f'{r["search_entries"]} searches, {float(r["follow_fraction"]):.1%} FOLLOW'
            elif r["delay_s"] is None:
                cell = "Failed"
            else:
                cell = f'{r["outcome"].capitalize()} · {delay_label(r["delay_s"])}'
            cells.append(cell)
        for baseline in ("M0", "M1"):
            history = paired.get((name, "M2"))
            other = paired.get((name, baseline))
            if name in events and history and other:
                delta = history["capped_delay_s"] - other["capped_delay_s"]
                cells.append(f"{delta:+.2f} s")
            else:
                cells.append("—")
        lines.append("| " + " | ".join([name, *cells]) + " |")
    lines += ["", "![Stable-follow delay per disturbance and policy](stable-delay.png)", "",
              "| Policy | Maintained / recovered / failed | Successes / disturbances | Mean recovered delay | Mean capped delay | Collision / runs | Unsafe follow / runs |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for policy in POLICIES:
        trials = [r for r in rows if r["policy"] == policy]
        if not trials:
            continue
        disturbances = [r for r in trials if r["outcome"] != "reference"]
        counts = [sum(r["outcome"] == k for r in disturbances) for k in ("maintained", "recovered", "failed")]
        delays = [r["delay_s"] for r in disturbances if r["outcome"] == "recovered"]
        capped = [r["capped_delay_s"] for r in disturbances]
        successes = f"{sum(counts[:2])}/{len(disturbances)}" if disturbances else "—"
        cells = [policy, " / ".join(map(str, counts)), successes,
                 delay_label(mean(delays) if delays else None), delay_label(mean(capped) if capped else None)]
        cells += [f"{sum(r[key] for r in trials)}/{len(trials)}" for key in ("collision", "unsafe")]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "Delay starts at disturbance end and stops at the start of a 2 s qualifying FOLLOW interval. "
              "Capped means and paired differences assign 12 s to failed runs. A negative difference is a lower capped score for M2. "
              "Safety counts include the normal reference when present."]
    if scenarios == ["pilot-turn"]:
        pilot_motion(output / "turn-motion.png")
        lines += ["", "![Yaw command and ground-truth distance during the right-turn pilot](turn-motion.png)", "",
                  "Positive yaw turns left. The solid vertical line marks turn end, the dashed line the 12 s deadline, "
                  "and the shaded band the qualifying distance. The score also requires a centred, correctly tracked person."]
    (output / "report.md").write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trials", nargs="?", type=Path, help="trials.csv from follow.batch (default: archived right-turn pilot)")
    parser.add_argument("-o", "--output", type=Path, help="directory for the Markdown report and figures")
    args = parser.parse_args()
    if args.trials:
        rows = read_trials(args.trials)
        write_report(rows, list(FORMAL), "Formal paired comparison", args.output or args.trials.parent)
    else:
        rows = [json.loads((folder / "result.json").read_text()) for folder in PILOT_DIRS]
        write_report(rows, ["pilot-turn"], "Phase A right-turn pilot", args.output or ROOT / "analysis" / "pilot-turn")


if __name__ == "__main__":
    main()
