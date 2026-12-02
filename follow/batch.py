import csv
import json
import subprocess
from datetime import datetime
from pathlib import Path
from statistics import mean

from .scenarios import FORMAL
from .settings import POLICIES, ROOT


def write_table(path, records):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)


def summarize(results):
    summary = []
    for policy in POLICIES:
        trials = [r for r in results if r["policy"] == policy]
        events = [r for r in trials if r["outcome"] != "reference"]
        normal = next(r for r in trials if r["outcome"] == "reference")
        recovered = [r["delay_s"] for r in events if r["outcome"] == "recovered"]
        summary.append(dict(
            policy=policy, disturbances=len(events), maintained=sum(r["outcome"] == "maintained" for r in events),
            recovered=len(recovered), failed=sum(r["outcome"] == "failed" for r in events),
            recovered_fraction=len(recovered) / len(events),
            success_fraction=mean(r["outcome"] in ("maintained", "recovered") for r in events),
            mean_recovery_s=round(mean(recovered), 3) if recovered else None,
            mean_capped_delay_s=round(mean(r["capped_delay_s"] for r in events), 3),
            runs=len(trials), collision_rate=mean(r["collision"] for r in trials),
            unsafe_follow_rate=mean(r["unsafe"] for r in trials), normal_searches=normal["search_entries"],
            normal_follow_fraction=normal["follow_fraction"]))
    return summary


def main():
    batch = Path("runs") / datetime.now().strftime("matrix-%Y%m%d-%H%M%S-%f")
    results = []
    for name in FORMAL:
        for policy in POLICIES:
            trial = batch / f"{name}-{policy}"
            print(f"{name} / {policy}", flush=True)
            subprocess.run(["scripts/run", name, policy, "0", str(trial)], cwd=ROOT, check=True)
            results.append(json.loads((ROOT / trial / "result.json").read_text()))
            write_table(ROOT / batch / "trials.csv", results)

    write_table(ROOT / batch / "summary.csv", summarize(results))
    print(batch / "summary.csv")


if __name__ == "__main__":
    main()
