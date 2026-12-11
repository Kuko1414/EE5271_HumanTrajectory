"""Predict the first search direction from a fixed-camera video, without ROS."""
import argparse
import csv
import math
from pathlib import Path

import cv2
import numpy as np

from .config import FRAME_MS
from .first_search import FirstSearch
from .perception import PersonTracker
from .recovery import Recovery
from .target_lock import TargetLock, frame_decision


def timed_frames(cap, fps):
    """Yield each frame on its playback clock and flag the project's inference cadence."""
    previous_t = None
    last_slot = -1
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        pts = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
        if previous_t is None:
            origin, t = pts, 0.
        else:
            t = pts - origin
            # Some MPEG-2 readers expose a negative missing-PTS sentinel.
            if origin < 0 or not math.isfinite(t) or t <= previous_t:
                t = previous_t + 1/fps
        slot = math.floor(t * 1000 / FRAME_MS + 1e-7)
        yield t, frame, slot != last_slot
        previous_t, last_slot = t, slot


def draw(frame, t, state, track, side):
    view = cv2.copyMakeBorder(frame, 0, 48, 0, 0, cv2.BORDER_CONSTANT)
    if track is not None:
        x1, y1, x2, y2 = map(int, track[:4])
        cv2.rectangle(view, (x1, y1), (x2, y2), (40, 220, 90), 2)
    if side:
        x = view.shape[1] // 2
        step = view.shape[1] // 5
        cv2.arrowedLine(view, (x, 45), (x + (step if side == "RIGHT" else -step), 45),
                        (0, 210, 255), 6, tipLength=.24)
    cv2.putText(view, f"{t:.2f}s   {state}   {side}", (12, view.shape[0]-15),
                cv2.FONT_HERSHEY_SIMPLEX, min(.75, view.shape[1]/460), (245, 245, 245), 1, cv2.LINE_AA)
    return view


def predict(source, folder, policy_name="M2", gamma=1.0):
    tracker, arrow = PersonTracker(), FirstSearch()
    policy = TargetLock() if policy_name == "M2-lock" else Recovery(policy_name)
    lut = np.rint(255 * (np.arange(256) / 255) ** gamma).astype(np.uint8) if gamma != 1 else None
    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise OSError(f"Could not open {source}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    width, height = (int(cap.get(prop)) for prop in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
    out_fps = min(fps, 25.)
    writer = cv2.VideoWriter(str(folder / f"{source.stem}-arrows.mp4"), cv2.VideoWriter_fourcc(*"avc1"),
                             out_fps, (width, height+48))
    events = []
    view = None
    written = 0
    try:
        if not writer.isOpened():
            raise OSError("OpenCV could not open the H.264 encoder")
        with (folder / "frames.csv").open("w", newline="") as stream:
            table = csv.writer(stream, lineterminator="\n")
            table.writerow(("video_s", "state", "track_id", "x1", "y1", "x2", "y2",
                            "first_arrow", "held_arrow"))
            for t, frame, sample in timed_frames(cap, fps):
                while written < math.ceil(t*out_fps - 1e-7):
                    writer.write(view)
                    written += 1
                if not sample:
                    continue
                if lut is not None:
                    frame = cv2.LUT(frame, lut)
                # A fixed camera has constant relative yaw. Zero clearance disables forward travel.
                _, track, (state, _, w) = frame_decision(policy, tracker, frame, t, 0., 0.)
                side, first = arrow.update(state, w, t)
                if first:
                    events.append((t, side))
                box = tuple(map(int, track[:4])) if track is not None else ("", "", "", "")
                table.writerow((f"{t:.6f}", state, int(track[4]) if track is not None else -1,
                                *box, side if first else "", side))
                view = draw(frame, t, state, track, side)
            if view is None:
                raise ValueError(f"No video frames in {source}")
            while written < math.ceil((t + 1/fps)*out_fps - 1e-7):
                writer.write(view)
                written += 1
    finally:
        cap.release()
        writer.release()
    return events


def score(events, truth, output):
    with truth.open(newline="") as source, output.open("w", newline="") as dest:
        writer = csv.writer(dest, lineterminator="\n")
        writer.writerow(("event", "start_s", "end_s", "side", "prediction_s", "prediction", "result"))
        for row in csv.DictReader(source):
            start, end = float(row["start_s"]), float(row["end_s"])
            first = next(((t, side) for t, side in events if start <= t < end), None)
            timestamp, side, result = "", "", "no_prediction"
            if first:
                t, side = first
                timestamp = f"{t:.3f}"
                result = "correct" if side == row["side"] else "wrong"
            writer.writerow((row["event"], start, end, row["side"], timestamp, side, result))
            print(row["event"], row["side"], side or "—", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--policy", choices=("M2", "M2-last", "M2-lock"), default="M2")
    p.add_argument("--gamma", type=float, default=1.0, help="Pixel exponent: below 1 brightens, above 1 darkens")
    p.add_argument("--truth", type=Path, help="CSV of independently marked exit intervals")
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    predictions = predict(args.video, args.output, args.policy, args.gamma)
    if args.truth:
        score(predictions, args.truth, args.output / "scores.csv")
