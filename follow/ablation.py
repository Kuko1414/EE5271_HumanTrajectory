"""Run the last-bearing ablation and pair the eight new trials with the formal M2 scores."""
import csv
import io
import json
import subprocess
from datetime import datetime
from zipfile import ZipFile

from .batch import write_table
from .config import ROOT
from .scenarios import CROSSINGS, START

ARCHIVE = ROOT / "results/matrix-20261204-160531-299198.zip"
ORIGINAL = ("left", "right", "short", "long")


def summarize_trial(result, frames, source):
    # The first search after disturbance onset can pause for CONFIRM.
    # A confirmed FOLLOW or TIMEOUT ends that loss episode.
    first = 0
    reversed_scan = False
    frames = list(frames)
    for row in frames:
        if float(row["t"]) < START:
            continue
        if first and row["state"] in ("FOLLOW", "TIMEOUT"):
            break
        if row["state"] == "SEARCH":
            sign = 1 if float(row["w"]) > 0 else -1
            if not first:
                first = sign
            reversed_scan |= sign != first
    return dict(scenario=result["scenario"], policy=result["policy"], source=source,
                first_scan={1: "left", -1: "right", 0: "none"}[first],
                reversed_scan=reversed_scan if first else None, outcome=result["outcome"],
                delay_s=result["delay_s"], capped_delay_s=result["capped_delay_s"],
                collision=result["collision"], unsafe=result["unsafe"], wrong_follow=result["wrong_follow"],
                pre_screen_wrong_follow=any(float(r["t"]) < START and r["state"] == "FOLLOW"
                                            and r["on_target"] == "False" for r in frames))


def main():
    batch = ROOT / "results/ablation" / datetime.now().strftime("batch-%Y%m%d-%H%M%S-%f")
    batch.mkdir(parents=True)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    rows = []
    with ZipFile(ARCHIVE) as archive:
        for name in (*ORIGINAL, *CROSSINGS):
            for policy in ("M2-last", "M2"):
                trial = f"{name}-{policy}"
                if name in ORIGINAL and policy == "M2":
                    member = f"{ARCHIVE.stem}/{trial}/"
                    result = json.loads(archive.read(member + "result.json"))
                    with archive.open(member + "frames.csv") as f:
                        rows.append(summarize_trial(result, csv.DictReader(io.TextIOWrapper(f)), "formal archive"))
                else:
                    folder = batch / trial
                    print(trial, flush=True)
                    subprocess.run(["scripts/run", name, policy, "1", str(folder.relative_to(ROOT))],
                                   cwd=ROOT, check=True)
                    result = json.loads((folder / "result.json").read_text())
                    with (folder / "frames.csv").open(newline="") as f:
                        rows.append(summarize_trial(result, csv.DictReader(f), "new"))
            write_table(batch / "paired.csv", rows)

    lines = ["# Bearing ablation", "", f"Implementation `{revision}`. Seed **5271**. "
             "Six pairs use eight new runs and four archived M2 runs. Times are simulated seconds.",
             "", "| Route | Policy | First scan | Reversed | Outcome | Delay (s) | Capped (s) | Collision | Unsafe | Wrong follow | Evidence |",
             "| --- | --- | --- | --- | --- | ---: | ---: | --- | --- | --- | --- |"]
    for row in rows:
        trial = f'{row["scenario"]}-{row["policy"]}'
        evidence = (f'[archive](../../{ARCHIVE.name})' if row["source"] == "formal archive" else
                    f'[frames]({trial}/frames.csv) · [video]({trial}/demo.mp4)')
        delay = "—" if row["delay_s"] is None else f'{row["delay_s"]:.2f}'
        reverse = {True: "yes", False: "no", None: "—"}[row["reversed_scan"]]
        cells = [row["scenario"], row["policy"], row["first_scan"], reverse, row["outcome"], delay,
                 f'{row["capped_delay_s"]:.2f}', str(int(row["collision"])), str(int(row["unsafe"])),
                 str(int(row["wrong_follow"])), evidence]
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "First scan is the first SEARCH command after the disturbance starts. "
              "Reversal is a change of scan direction within that loss episode. A failed run has no measured delay "
              "and receives 12 s only in the capped score. Archive members use the route-policy directory names."]
    (batch / "report.md").write_text("\n".join(lines) + "\n")
    print(batch.relative_to(ROOT) / "report.md")


if __name__ == "__main__":
    main()
