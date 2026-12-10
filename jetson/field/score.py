"""Combine independent wide-camera annotations with the recorded decisions."""
import argparse
import csv
from pathlib import Path

from .capture import ROUTES

FIELDS = ("take", "route", "status", "wide_file", "phone_sync_s", "camera_sync_s",
          "start_s", "end_s", "side", "band_start_s", "band_end_s", "robot_travel_m",
          "person_travel_m", "stopping_travel_m", "contact", "unsafe", "notes")


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def manifest(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / "ground-truth.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for i, route in enumerate(ROUTES, 1):
            writer.writerow(dict(take=f"T{i:02d}", route=route, status="pending"))


def grade(root, trial, route):
    result = dict(take=trial["take"], route=route, status=trial["status"], outcome="",
                  side=trial["side"], prediction="", delay_s="", stable_s="",
                  robot_travel_m=trial["robot_travel_m"], person_travel_m=trial["person_travel_m"],
                  stopping_travel_m=trial["stopping_travel_m"], contact=trial["contact"],
                  unsafe=trial["unsafe"])
    if result["status"] != "completed":
        result["outcome"] = result["status"]
        return result
    if not trial["wide_file"] or not (root / trial["wide_file"]).is_file():
        raise ValueError(f'{trial["take"]} requires its wide-camera video')
    rows = read(root / "formal" / trial["take"] / "decisions.csv")
    offset = float(trial["camera_sync_s"]) - float(trial["phone_sync_s"])
    start, end = (float(trial[k]) + offset for k in ("start_s", "end_s"))
    if start >= end:
        raise ValueError(f'{trial["take"]} requires an increasing event window')
    during = [row for row in rows if start <= float(row["capture_s"]) < end]
    if route != "normal":
        if trial["side"] not in ("LEFT", "RIGHT"):
            raise ValueError(f'{trial["take"]} needs the observed exit or emergence side')
        first = next((row for row in during if row["first_prediction"] == "True"), None)
        if first:
            result.update(prediction=first["prediction"], delay_s=first["prediction_delay_s"],
                          outcome="correct" if first["prediction"] == trial["side"] else "wrong")
        else:
            result["outcome"] = "no_prediction"
        return result

    best = 0.
    boundaries = [[float(t) + offset for t in trial[k].split("|") if t]
                  for k in ("band_start_s", "band_end_s")]
    for low, high in zip(*boundaries, strict=True):
        since = previous = None
        for row in during:
            t = float(row["capture_s"])
            center = (float(row["x1"]) + float(row["x2"])) / 2
            if low <= t <= high and row["state"] == "FOLLOW" and abs(center - 320) <= 128:
                if previous is None or not 0 < t - previous <= .35:
                    since = t
                best = max(best, t - since)
                previous = t
            else:
                previous = None
    if any(not trial[key] for key in ("robot_travel_m", "person_travel_m", "stopping_travel_m", "contact", "unsafe")):
        result["outcome"] = "unscored"
        return result
    travelled = float(trial["robot_travel_m"]) > 0 and float(trial["person_travel_m"]) > 0
    clean = trial["contact"] == "0" and trial["unsafe"] == "0"
    result.update(stable_s=round(best, 3), outcome="stable" if best >= 2 and travelled and clean else "failed")
    return result


def report(root):
    truth = {t["take"]: t for t in read(root / "ground-truth.csv")}
    results = [grade(root, truth[f"T{i:02d}"], route) for i, route in enumerate(ROUTES, 1)]
    with (root / "scores.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)
    for normal, label, success in ((True, "normal following", "stable"), (False, "direction", "correct")):
        group = [r for r in results if (r["route"] == "normal") == normal]
        pending = sum(r["status"] == "pending" for r in group)
        n = sum(r["outcome"] == success for r in group)
        if pending:
            print(f"{label}: {len(group)-pending}/{len(group)} attempts accounted for; {pending} pending")
        else:
            print(f"{label}: {n}/{len(group)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "report"))
    parser.add_argument("--root", type=Path, default=Path("runs/field"))
    args = parser.parse_args()
    (manifest if args.action == "init" else report)(args.root)
