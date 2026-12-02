from itertools import groupby

from .scenarios import START
from .settings import DESIRED_RANGE, FRAME_MS


def longest_gap(rows, missing):
    return round(max((sum(1 for _ in group) * FRAME_MS / 1000
                      for absent, group in groupby(rows, key=missing) if absent), default=0.0), 3)


def score(rows, scene):
    collision = any(r["collision"] for r in rows)
    wrong = any(r["state"] == "FOLLOW" and not r["on_target"] for r in rows)
    acquired = any(r["state"] == "FOLLOW" and r["on_target"] for r in rows if r["t"] < START)
    delay = None
    for ok, block in groupby((r for r in rows if r["t"] >= scene.end), key=lambda r: (
            r["state"] == "FOLLOW" and r["on_target"] and abs(r["error"]) <= 0.20
            and abs(r["range_m"] - DESIRED_RANGE) <= 0.5)):
        if ok:
            block = list(block)
            start = block[0]["t"]
            if block[-1]["t"] - start >= 2.0 and start <= scene.end + 12.0:
                delay = round(start - scene.end, 3)
                break
    if not scene.duration:
        outcome = "reference"
    elif not acquired or collision or wrong or delay is None:
        outcome = "failed"
    elif any(r["track_id"] < 0 for r in rows if START <= r["t"] <= scene.end + delay):
        outcome = "recovered"
    else:
        outcome = "maintained"
    return dict(outcome=outcome, delay_s=delay if outcome in ("recovered", "maintained") else None,
                capped_delay_s=None if not scene.duration else 12.0 if outcome == "failed" else delay,
                collision=collision, unsafe=any(r["unsafe"] for r in rows), wrong_follow=wrong,
                max_track_gap_s=longest_gap(rows, lambda r: r["track_id"] < 0),
                max_detection_gap_s=longest_gap(rows, lambda r: not r["detected"]),
                search_entries=sum(r["state"] == "SEARCH" and prev["state"] != "SEARCH"
                                   for prev, r in zip(rows, rows[1:])),
                follow_fraction=round(sum(r["state"] == "FOLLOW" for r in rows) / len(rows), 3))
