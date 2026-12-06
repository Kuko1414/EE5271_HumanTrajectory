"""Run the teaching-wing identity challenge on the local simulator."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from statistics import mean

from .batch import write_table
from .config import ROOT
from .identity_scene import METHODS, SWAPS


def run_trial(batch, name, method):
    folder = batch / f"{name}-{method}"
    subprocess.run(["scripts/run", name, method, "1", str(folder.relative_to(ROOT))], cwd=ROOT, check=True)
    return json.loads((folder / "result.json").read_text())


def summarize(rows):
    summary = []
    for method in METHODS:
        group = [r for r in rows if r["policy"] == method]
        delays = [r["delay_s"] for r in group if r["outcome"] == "correct"]
        counts = {k: sum(r["outcome"] == k for r in group) for k in ("correct", "wrong", "unconfirmed")}
        summary.append(dict(method=method, runs=len(group), **counts,
                            mean_correct_delay_s=round(mean(delays), 2) if delays else None,
                            mean_hold_s=round(mean(r["hold_s"] for r in group), 2),
                            collisions=sum(r["collision"] for r in group), unsafe=sum(r["unsafe"] for r in group)))
    return summary


def main():
    batch = ROOT / "results/identity" / datetime.now().strftime("batch-%Y%m%d-%H%M%S-%f")
    batch.mkdir(parents=True)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    (batch / "revision.txt").write_text(revision + "\n")
    rows = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name in SWAPS:
            print(name, flush=True)
            jobs = [pool.submit(run_trial, batch, name, method) for method in METHODS]
            rows.extend(job.result() for job in jobs)
            write_table(batch / "trials.csv", rows)
    write_table(batch / "summary.csv", summarize(rows))
    print(batch.relative_to(ROOT))


if __name__ == "__main__":
    main()
