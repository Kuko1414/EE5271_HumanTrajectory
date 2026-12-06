import csv
import json
import os
from array import array
from math import dist, pi, sin
from pathlib import Path

import cv2
import numpy as np
import rclpy
from controller import Supervisor
from rclpy.node import Node
from recovery_interfaces.srv import FollowFrame

from follow.scenarios import CROSSINGS, CROSSING_PILOTS, FORMAL, PILOTS
from follow.identity_scene import OUTFITS, SWAPS, SWAP_PILOTS, Swap, identity_score, match_person
from follow.score import score
from follow.config import AXLE_LENGTH, FRAME_MS, UNSAFE_RANGE, WHEEL_RADIUS


class Walker:
    def __init__(self, node):
        self.position = node.getField("translation")
        self.rotation = node.getField("rotation")
        self.joints = [node.getField(side + part + "Angle") for side, part in
                       (("left", "Leg"), ("right", "Leg"), ("left", "Arm"), ("right", "Arm"))]

    def move(self, pose):
        x, y, heading, travelled = pose
        swing = sin(2 * pi * travelled / 1.25)
        self.position.setSFVec3f([x, y, 1.27])
        self.rotation.setSFRotation([0, 0, 1, heading])
        for joint, angle in zip(self.joints, (0.32, -0.32, -0.28, 0.28)):
            joint.setSFFloat(angle * swing)


class Scene:
    def __init__(self, robot, scenario):
        self.person = robot.getFromDef("PERSON")
        self.walker = Walker(self.person)
        self.screen = robot.getFromDef("SCREEN").getField("translation")
        self.scenario = scenario

    def advance(self, t):
        self.walker.move(self.scenario.pose(t))
        self.screen.setSFVec3f([1.6, self.scenario.screen_y(t), 1.1])


class SwapScene(Scene):
    def __init__(self, robot, scenario):
        super().__init__(robot, scenario)
        shirt, pants = (" ".join(map(str,color)) for color in OUTFITS[scenario.outfit])
        x,y,_,_ = scenario.other_pose(0)
        robot.getRoot().getField("children").importMFNodeFromString(-1,
            f'DEF DISTRACTOR Pedestrian {{ translation {x} {y} 1.27 name "walker B" controller "<none>" '
            f'controllerArgs ["animated"] enableBoundingObject TRUE shirtColor {shirt} pantsColor {pants} }}')
        self.other = robot.getFromDef("DISTRACTOR")
        self.other_walker = Walker(self.other)
        self.names = {self.person.getId(): "A", self.other.getId(): "B"}

    def advance(self, t):
        super().advance(t)
        self.other_walker.move(self.scenario.other_pose(t))

    def truth(self, camera):
        boxes = {}
        for obj in camera.getRecognitionObjects():
            name = self.names.get(obj.getId())
            if name:
                x,y = obj.getPositionOnImage()
                w,h = obj.getSizeOnImage()
                boxes[name] = [x-w/2,y-h/2,x+w/2,y+h/2]
        return boxes


def on_person(camera, identity, box):
    # Ground truth stays in the evaluator. Match the tracked box to the visible actor.
    for obj in camera.getRecognitionObjects():
        if obj.getId() == identity:
            cx, cy = obj.getPositionOnImage()
            w, h = obj.getSizeOnImage()
            x1, y1, x2, y2 = box
            overlap = max(0, min(x2, cx+w/2) - max(x1, cx-w/2)) * max(0, min(y2, cy+h/2) - max(y1, cy-h/2))
            union = (x2-x1) * (y2-y1) + w*h - overlap
            return overlap >= 0.25 * union
    return False


def overlay(video, bgra, decision, t, label):
    frame = cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)
    if decision.track_id >= 0:
        x1, y1, x2, y2 = decision.box
        cv2.rectangle(frame, (x1, y1), (x2, y2), (35, 220, 80), 2)
    frame = cv2.copyMakeBorder(frame, 0, 48, 0, 0, cv2.BORDER_CONSTANT)
    cv2.putText(frame, f"{label} | {t:.2f}s | {decision.state}", (6, 338),
                cv2.FONT_HERSHEY_SIMPLEX, 0.47, (255, 255, 255), 1, cv2.LINE_AA)
    v, w = decision.command.linear.x, decision.command.angular.z
    cv2.putText(frame, f"track {decision.track_id}    v {v:.2f} m/s    w {w:+.2f} rad/s", (6, 359),
                cv2.FONT_HERSHEY_SIMPLEX, 0.43, (190, 220, 220), 1, cv2.LINE_AA)
    video.write(frame)


def main():
    scene_name, policy = os.environ["SCENE"], os.environ["POLICY"]
    scenario = (FORMAL | PILOTS | CROSSINGS | CROSSING_PILOTS | SWAPS | SWAP_PILOTS)[scene_name]
    out = Path(os.environ["RUN_DIR"])
    robot = Supervisor()
    base = robot.getSelf()
    swap = isinstance(scenario, Swap)
    scene = SwapScene(robot, scenario) if swap else Scene(robot, scenario)
    obstacles = (scene.person, robot.getFromDef("SCREEN"), robot.getFromDef("HALL"))
    if swap:
        obstacles += (scene.other,)
    camera, lidar = (robot.getDevice(name) for name in ("rgb", "lidar"))
    left, right = (robot.getDevice(name) for name in ("left", "right"))
    enc_l, enc_r = (robot.getDevice(name + " encoder") for name in ("left", "right"))
    for device in (camera, lidar, enc_l, enc_r):
        device.enable(FRAME_MS)
    camera.recognitionEnable(FRAME_MS)
    for motor in (left, right):
        motor.setPosition(float("inf"))
        motor.setVelocity(0)
    rclpy.init()
    node = Node("webots_trial")
    client = node.create_client(FollowFrame, "follow_frame")
    client.wait_for_service()
    width, height = camera.getWidth(), camera.getHeight()
    video = None
    if os.environ["RECORD"] == "1":
        video = cv2.VideoWriter(str(out / "demo.mp4"), cv2.VideoWriter_fourcc(*"mp4v"),
                                1000 / FRAME_MS, (width, height + 48))
    rows = []
    tick_ms = int(robot.getBasicTimeStep())
    for body in (base, *obstacles):
        body.enableContactPointsTracking(tick_ms, True)
    ticks = round((scenario.end + (12 if swap else 15)) * 1000 / FRAME_MS)
    for frame in range(1, ticks + 1):
        collision = False
        for i in range(FRAME_MS // tick_ms):
            t = ((frame - 1) * FRAME_MS + (i + 1) * tick_ms) / 1000
            scene.advance(t)
            robot.step(tick_ms)
            # Each body reports its own solid ID. A physical contact has the same world
            # position on both bodies, including contacts with the pedestrian's limbs.
            base_contacts = {p.point for p in base.getContactPoints(True)}
            collision |= any(p.point in base_contacts for obj in obstacles
                             for p in obj.getContactPoints(True))
        req = FollowFrame.Request()
        ms = frame * FRAME_MS
        req.image.header.stamp.sec = ms // 1000
        req.image.header.stamp.nanosec = (ms % 1000) * 1000000
        req.image.width, req.image.height = width, height
        req.image.encoding, req.image.step = "bgra8", width * 4
        pixels = camera.getImage()
        req.image.data = array("B", pixels)
        req.yaw = WHEEL_RADIUS * (enc_r.getValue() - enc_l.getValue()) / AXLE_LENGTH
        req.front_clearance = min(lidar.getRangeImage())
        future = client.call_async(req)
        rclpy.spin_until_future_complete(node, future)
        reply = future.result()
        v, w = reply.command.linear.x, reply.command.angular.z
        left.setVelocity((v - AXLE_LENGTH * w / 2) / WHEEL_RADIUS)
        right.setVelocity((v + AXLE_LENGTH * w / 2) / WHEEL_RADIUS)
        distance = dist(base.getPosition()[:2], scene.person.getPosition()[:2])
        fresh = reply.track_id >= 0
        extra = {}
        if swap:
            truth = scene.truth(camera)
            actor = match_person(reply.box, truth.get("A"), truth.get("B")) if fresh else "none"
            other_distance = dist(base.getPosition()[:2], scene.other.getPosition()[:2])
            extra = dict(actor=actor, truth_boxes=json.dumps(truth), range_b_m=other_distance)
            on_target = actor=="A"
        else:
            on_target = fresh and on_person(camera, scene.person.getId(), reply.box)
        row = dict(t=t, state=reply.state, detected=reply.detected, track_id=reply.track_id,
                   on_target=on_target,
                   error=(reply.box[0] + reply.box[2]) / (2 * width) - 0.5 if fresh else None,
                   range_m=distance, yaw=req.yaw, clearance_m=req.front_clearance,
                   v=v, w=w, collision=collision, unsafe=reply.state == "FOLLOW" and min(distance, extra.get("range_b_m",distance)) < UNSAFE_RANGE,
                   inference_ms=round(reply.inference_ms, 2), **extra)
        rows.append(row)
        if video:
            bgra = np.frombuffer(pixels, np.uint8).reshape(height, width, 4)
            overlay(video, bgra, reply, t, policy if swap else f"{policy} {scene_name}")
    if video:
        video.release()
    with (out / "frames.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    seed = robot.getFromDef("WORLD").getField("randomSeed").getSFInt32()
    result = dict(scenario=scene_name, policy=policy, seed=seed, frame_period_ms=FRAME_MS,
                  disturbance_end_s=scenario.end, **(identity_score(rows, scenario) if swap else score(rows, scenario)))
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)
    node.destroy_node()
    rclpy.shutdown()
    robot.simulationQuit(0)
    robot.step(tick_ms)


if __name__ == "__main__":
    main()
