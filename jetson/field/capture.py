"""Record one hardware take. This process only subscribes to the robot."""
import argparse
import json
import os
import signal
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROUTES = ("normal", "exit-left", "cross-right", "exit-right", "cross-left",
          "normal", "cross-left", "exit-right", "cross-right", "exit-left")
TOPICS = (
    "/camera/image_raw/compressed", "/camera/camera_info", "/follow/decision",
    "/follow/cmd_vel", "/cmd_vel", "/mechdog/rpy", "/mechdog/front_range",
    "/mechdog/gait_command", "/mechdog/motion_enabled",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("pilot", "formal", "pickup"))
    parser.add_argument("take", help="formal: T01–T10; otherwise a short take name")
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    if args.kind == "formal":
        route = dict(zip((f"T{i:02d}" for i in range(1, 11)), ROUTES))[args.take]
        name = args.take
    else:
        route = args.take
        name = f"{stamp}-{args.take}"
    folder = Path("runs/field") / args.kind / name
    folder.mkdir(parents=True)  # A completed or interrupted formal take keeps its ID.
    defaults = Path("/etc/default/ee5271-mechdog")
    parameters = {}
    keys = {"MODEL_PATH", "MODEL_INPUT_SIZE", "DETECTION_CONFIDENCE", "NMS_IOU", "SORT_MAX_AGE",
            "SORT_MIN_HITS", "SORT_IOU", "TARGET_HEIGHT", "FRONT_STOP", "HORIZONTAL_FOV",
            "MECHDOG_POLICY", "MECHDOG_FOLLOW_OUTPUT", "MECHDOG_EXTENDED_IMU"}
    for path in (Path(".env.example"), Path(".env"), defaults):
        if path.exists():
            for line in path.read_text().splitlines():
                key, _, value = line.partition("=")
                if key in keys:
                    parameters[key] = value.strip()
    parameters.setdefault("HORIZONTAL_FOV", "1.04")
    meta = dict(kind=args.kind, take=args.take, planned_route=route, started=stamp,
                requested_seconds=args.seconds, parameters=parameters, status="recording")
    meta_file = folder / "take.json"
    meta_file.write_text(json.dumps(meta, indent=2) + "\n")
    with (folder/"record.log").open("w") as log:
        child = subprocess.Popen(["ros2", "bag", "record", "-s", "sqlite3", "-o", str(folder/"bag"), *TOPICS],
                                 stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        print(folder, flush=True)
        try:
            child.wait(timeout=args.seconds)
            meta["status"] = "recorder_exited"
        except subprocess.TimeoutExpired:
            meta["status"] = "recorded"
        except KeyboardInterrupt:
            meta["status"] = "operator_stopped"
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGINT)
                child.wait(timeout=20)
            meta["bag_exit"] = child.returncode
            meta["finished_ns"] = time.time_ns()
            meta_file.write_text(json.dumps(meta, indent=2) + "\n")
    if child.returncode not in (0, -signal.SIGINT) or not (folder/"bag/metadata.yaml").is_file():
        raise SystemExit(f"Recording incomplete. See {folder}/record.log")


if __name__ == "__main__":
    main()
