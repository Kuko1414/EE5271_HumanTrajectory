"""Evaluate one run against Webots ground truth, outside the controller."""
from .config import DESIRED_RANGE
from .scenarios import START


def score(rows, scene):
    collision = any(row["collision"] for row in rows)
    wrong = any(r["state"] == "FOLLOW" and not r["on_target"] for r in rows)
    acquired = any(r["state"] == "FOLLOW" and r["on_target"] for r in rows if r["t"] < START)
    outcome = "failed" if scene.duration else "reference"
    delay = None
    if scene.duration and acquired and not collision and not wrong:
        start = None
        lost = False
        for r in rows:
            if r["t"] >= START and r["track_id"] < 0:
                lost = True
            if r["t"] < scene.end:
                continue
            # Require two continuous seconds of centered following at the target range.
            if (r["state"] != "FOLLOW" or not r["on_target"] or abs(r["error"]) > 0.20
                    or abs(r["range_m"] - DESIRED_RANGE) > 0.5):
                start = None
            elif start is None:
                start = r["t"]
            elif r["t"] - start >= 2.0:
                if start <= scene.end + 12.0:
                    outcome = "recovered" if lost else "maintained"
                    delay = round(start - scene.end, 3)
                break
    return dict(outcome=outcome, delay_s=delay, collision=collision, wrong_follow=wrong,
                unsafe=any(r["unsafe"] for r in rows))
