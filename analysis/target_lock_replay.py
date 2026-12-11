"""Compare target association methods from the same annotated click and YOLO/SORT candidates."""
import argparse
import csv
from pathlib import Path

import cv2

from follow.association import Association, MIN_APPEARANCE, clothing_features
from follow.first_search import FirstSearch
from follow.perception import PersonTracker, box_area
from follow.recovery import Recovery
from follow.target_lock import TargetLock
from follow.video import draw, timed_frames


def observations(source):
    cap = cv2.VideoCapture(str(source))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width, height = (int(cap.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
    tracker = PersonTracker()
    samples = []
    try:
        for t, img, sample in timed_frames(cap, fps):
            if sample:
                _, tracks = tracker.observations(img)
                samples.append((t, tracks, clothing_features(img, tracks)))
    finally:
        cap.release()
    return width, height, samples


def contains(tr, x, y):
    return tr[0] <= x <= tr[2] and tr[1] <= y <= tr[3]


def episode(case, method, width, height, samples):
    appearance = Association("shirt-pants") if method == "id_appearance" else None
    policy = TargetLock() if method == "M2-lock" else Recovery("M2", confirm_switch=bool(appearance))
    arrow = FirstSearch()
    seed_t, last_t = float(case["seed_s"]), float(case["return_s"] or case["end_s"])
    sx, sy = int(case["seed_x"]), int(case["seed_y"])
    seed_id = active_id = None
    searching = False
    for t, tracks, features in samples:
        sample_time = round(t, 6)
        if sample_time < seed_t:
            continue
        if sample_time > last_t:
            break
        if sample_time == seed_t:
            track = max((tr for tr in tracks if contains(tr, sx, sy)), key=box_area, default=None)
            if track is not None:
                seed_id = active_id = int(track[4])
                if method == "M2-lock":
                    policy.active_id = seed_id
                if appearance:
                    appearance.template = next(feat for tr, feat in zip(tracks, features) if tr[4] == seed_id)
        if method == "M2-lock":
            track, (state, _, w) = policy.step_tracks(
                t, 0., 0., tracks if seed_id is not None else [], width, height, lambda: features)
            side, first = arrow.update(state, w, t)
            yield t, seed_id, state, track, side, first
            continue
        if seed_id is None:
            track = None
        elif sample_time == seed_t or method == "fixed_id":
            track = next((tr for tr in tracks if tr[4] == seed_id), None)
        elif appearance:
            bearing = policy.projected_bearing() if policy.history else None
            best, _, candidates = appearance.select_features(tracks, features, width, 0., bearing)
            track = next((tr for tr, c in zip(tracks, candidates)
                          if tr[4] == active_id and c["appearance"] >= MIN_APPEARANCE), None)
            if track is None and searching:
                track = best
        else:
            track = max(tracks, key=box_area, default=None)
        state, _, w = policy.step(t, 0., 0., track, width, height)
        if state == "FOLLOW":
            active_id = int(track[4])
            searching = False
        elif state == "SEARCH":
            searching = True
        side, first = arrow.update(state, w, t)
        yield t, seed_id, state, track, side, first


def trial(case, method, width, height, samples):
    check_t, start, end = (float(case[k]) for k in ("visible_s", "exit_s", "end_s"))
    vx, vy = int(case["visible_x"]), int(case["visible_y"])
    return_s = float(case["return_s"]) if case["return_s"] else None
    visible_follow = wrong_follow = window_frames = 0
    first_new = displayed = current_arrow_s = new_s = displayed_s = ""
    return_hit = 0 if return_s is not None else ""
    seed_id = None
    for t, seed_id, state, track, side, first in episode(case, method, width, height, samples):
        sample_time = round(t, 6)
        if first:
            current_arrow_s = sample_time
        if sample_time == check_t and state == "FOLLOW":
            visible_follow = int(contains(track, vx, vy))
        if sample_time == return_s and state == "FOLLOW":
            return_hit = int(contains(track, int(case["return_x"]), int(case["return_y"])))
        if start <= t < end:
            window_frames += 1
            wrong_follow += int(state == "FOLLOW")
            if not first_new and first:
                first_new, new_s = side, sample_time
            if not displayed and side:
                displayed, displayed_s = side, current_arrow_s
    return dict(scene=case["scene"], event=case["event"], actual=case["side"], method=method,
                seed_id=seed_id, visible_follow=visible_follow, window_frames=window_frames,
                follow_after_exit=wrong_follow, first_new=first_new, first_new_s=new_s,
                displayed=displayed, displayed_s=displayed_s, return_follow=return_hit)


def comparison_video(source, output, case, width, height, samples):
    methods = ("largest", "M2-lock")
    panels = [episode(case, m, width, height, samples) for m in methods]
    decisions = {round(pair[0][0], 6): pair for pair in zip(*panels)}
    cap = cv2.VideoCapture(str(source))
    fps = cap.get(cv2.CAP_PROP_FPS)
    writer = cv2.VideoWriter(str(output), cv2.VideoWriter_fourcc(*"avc1"), fps, (2*width, height+82))
    try:
        view = None
        start, end = float(case["seed_s"]), float(case["end_s"])
        written = 0
        for t, frame, _ in timed_frames(cap, fps):
            t = round(t, 6)
            while view is not None and written < round((min(t, end)-start)*fps):
                writer.write(view)
                written += 1
            if t >= end:
                break
            pair = decisions.get(t)
            if pair:
                views = []
                for method, (_, _, state, track, side, _) in zip(methods, pair):
                    panel = draw(frame, t, state, track, side)
                    panel = cv2.copyMakeBorder(panel, 34, 0, 0, 0, cv2.BORDER_CONSTANT)
                    cv2.putText(panel, method, (9, 24), cv2.FONT_HERSHEY_SIMPLEX, .65, (255, 255, 255), 1)
                    views.append(panel)
                view = cv2.hconcat(views)
        else:
            while view is not None and written < round((min(t+1/fps, end)-start)*fps):
                writer.write(view)
                written += 1
    finally:
        cap.release()
        writer.release()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("points", type=Path)
    p.add_argument("scene")
    p.add_argument("output", type=Path)
    p.add_argument("--methods", nargs="+", choices=("largest", "fixed_id", "id_appearance", "M2-lock"),
                   default=("largest", "fixed_id", "id_appearance"))
    p.add_argument("--comparison", type=Path, help="side-by-side MP4 for the scene's first event")
    args = p.parse_args()
    width, height, samples = observations(args.video)
    with args.points.open() as f:
        cases = [r for r in csv.DictReader(f) if r["scene"] == args.scene]
    results = [trial(c, m, width, height, samples) for c in cases for m in args.methods]
    with args.output.open("w", newline="") as f:
        table = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        table.writeheader()
        table.writerows(results)
    if args.comparison:
        comparison_video(args.video, args.comparison, cases[0], width, height, samples)
