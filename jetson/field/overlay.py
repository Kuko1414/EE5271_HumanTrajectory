"""Shared live/replay renderer. Use the source capture stamp for every box."""
from collections import OrderedDict
import csv
from pathlib import Path
import sys

import cv2
import numpy as np
from geometry_msgs.msg import Twist, Vector3Stamped
from recovery_interfaces.msg import FollowDecision
from sensor_msgs.msg import CompressedImage, Range
from std_msgs.msg import Bool, UInt8

TYPES = {"/camera/image_raw/compressed": CompressedImage, "/follow/decision": FollowDecision,
         "/mechdog/rpy": Vector3Stamped, "/mechdog/front_range": Range,
         "/mechdog/motion_enabled": Bool, "/mechdog/gait_command": UInt8,
         "/follow/cmd_vel": Twist, "/cmd_vel": Twist}
NS = 1_000_000_000


def stamp(header):
    return header.stamp.sec * NS + header.stamp.nanosec


class FirstSearch:
    def __init__(self):
        self.seen = False
        self.loss = None
        self.side = ""

    def update(self, state, w, capture):
        if state in ("FOLLOW", "TIMEOUT", "STOPPED"):
            self.seen, self.loss, self.side = state == "FOLLOW", None, ""
        elif state not in ("WAIT", "CONFIRM", "SEARCH", "HOLD_ID"):
            # A missing sensor sample hides the arrow for this callback. The
            # next fresh controller decision still belongs to the same track loss.
            return "", False
        if self.seen and self.loss is None and state == "WAIT":
            self.loss = capture
        first = self.seen and state == "SEARCH" and not self.side and w != 0
        if first:
            self.side = "LEFT" if w > 0 else "RIGHT"
        return self.side, first


class View:
    def __init__(self):
        self.images = OrderedDict()
        self.search = FirstSearch()
        self.decision = None
        self.received = self.capture = 0
        self.side = ""
        self.signals = {}

    def feed(self, topic, m, now):
        if topic == "/camera/image_raw/compressed":
            self.images[stamp(m.header)] = m.data
            if len(self.images) > 64:
                self.images.popitem(last=False)
        elif topic == "/follow/decision":
            self.decision, self.received, self.capture = m, now, stamp(m.header)
            self.side, first = self.search.update(m.state, m.command.angular.z, self.capture)
            return dict(receive_ns=now, decision_stamp_ns=self.capture, frame_id=m.header.frame_id,
                        state=m.state, detected=m.detected, track_id=m.track_id,
                        x1=m.box[0], y1=m.box[1], x2=m.box[2], y2=m.box[3],
                        prediction=self.side, first_prediction=first, loss_ns=self.search.loss,
                        prediction_delay_s=(round((self.capture-self.search.loss)/NS,3)
                                            if first and self.search.loss is not None else None),
                        raw_v=m.command.linear.x, raw_w=m.command.angular.z,
                        inference_ms=m.inference_ms, **self.signals)
        elif topic == "/mechdog/rpy":
            self.signals.update(yaw_rad=m.vector.z, yaw_stamp_ns=stamp(m.header))
        elif topic == "/mechdog/front_range":
            self.signals.update(range_m=m.range, range_stamp_ns=stamp(m.header))
        elif topic == "/mechdog/gait_command":
            self.signals.update(gait=m.data, gait_receive_ns=now)
        elif topic == "/mechdog/motion_enabled":
            self.signals.update(armed=m.data, armed_receive_ns=now)
        elif topic in ("/cmd_vel", "/follow/cmd_vel"):
            prefix = "drive" if topic == "/cmd_vel" else "shadow"
            self.signals.update({prefix+"_v":m.linear.x, prefix+"_w":m.angular.z, prefix+"_receive_ns":now})

    def draw(self, now, elapsed):
        dec = self.decision
        recent = dec is not None and now-self.received <= .6*NS
        matched = recent and dec.header.frame_id and self.capture in self.images and now-self.capture < NS
        latest = next(reversed(self.images), 0)
        key = self.capture if matched else latest
        if key and now-key < NS:
            frame = cv2.imdecode(np.frombuffer(self.images[key], np.uint8), cv2.IMREAD_COLOR)
        else:
            frame = np.zeros((480,640,3), np.uint8)
        if matched and dec.track_id >= 0:
            a,b,c,d = dec.box
            cv2.rectangle(frame,(a,b),(c,d),(40,225,90),2)
        frame = cv2.copyMakeBorder(frame,0,76,0,0,cv2.BORDER_CONSTANT)
        state = dec.state if recent else "NO_DECISION"
        side = self.side if matched else ""
        if side:
            center = frame.shape[1]//2
            cv2.arrowedLine(frame,(center,55),(center+(120 if side=="RIGHT" else -120),55),
                            (0,210,255),7,tipLength=.24)
        gait, armed = self.signals.get("gait","?"), self.signals.get("armed")
        mode = {True:"ARMED",False:"LOCKED",None:"UNKNOWN"}[armed]
        frame_time = f"frame {elapsed+(key-now)/NS:.2f}s" if key and now-key < NS else "no frame"
        for j,line in enumerate((f"{elapsed:6.1f}s   {state}   {side}",
                                 f"{mode}    serial gait {gait}    {frame_time}")):
            cv2.putText(frame,line,(12,frame.shape[0]-45+j*30),cv2.FONT_HERSHEY_SIMPLEX,.72,
                        (242,242,242),1,cv2.LINE_AA)
        return frame


def render(folder):
    import rosbag2_py
    from rclpy.serialization import deserialize_message
    reader = rosbag2_py.SequentialReader()
    reader.open(rosbag2_py.StorageOptions(uri=str(folder/"bag"),storage_id="sqlite3"),
                rosbag2_py.ConverterOptions("cdr","cdr"))
    view = View()
    rows, origin, writer = [], None, None
    fps = 10
    idx = 0
    def write_frame(t):
        nonlocal writer
        frame = view.draw(t,(t-origin)/NS)
        if writer is None:
            writer = cv2.VideoWriter(str(folder/"onboard.mp4"),cv2.VideoWriter_fourcc(*"avc1"),
                                     fps, (frame.shape[1],frame.shape[0]))
            if not writer.isOpened():
                raise RuntimeError("OpenCV could not open the H.264 encoder")
        writer.write(frame)
    try:
        while reader.has_next():
            topic, data, t = reader.read_next()
            if origin is None:
                origin = t
            while origin+idx*(NS//fps) < t:
                write_frame(origin+idx*(NS//fps))
                idx += 1
            if topic in TYPES:
                row = view.feed(topic,deserialize_message(data,TYPES[topic]),t)
                if row is not None:
                    row["video_s"] = round((t-origin)/NS,3)
                    row["capture_s"] = round((row["decision_stamp_ns"]-origin)/NS,3)
                    rows.append(row)
        if origin is not None:
            write_frame(origin+idx*(NS//fps))
    finally:
        if writer is not None:
            writer.release()
    if not rows:
        raise RuntimeError("Bag contains no decisions")
    with (folder/"decisions.csv").open("w",newline="") as stream:
        table=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        table.writeheader()
        table.writerows(rows)
    print(folder/"onboard.mp4",len(rows),"decisions",flush=True)


def preview():
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    rclpy.init()
    node=rclpy.create_node("ee5271_field_preview")
    view=View()
    pub=node.create_publisher(CompressedImage,"/follow/preview/compressed",1)
    clock=node.get_clock()
    origin=clock.now().nanoseconds
    for topic,cls in TYPES.items():
        node.create_subscription(cls,topic,lambda m,k=topic:view.feed(k,m,clock.now().nanoseconds),
                                 qos_profile_sensor_data)
    def publish():
        if pub.get_subscription_count():
            now=clock.now()
            ok,jpg=cv2.imencode(".jpg",view.draw(now.nanoseconds,(now.nanoseconds-origin)/NS),
                                [cv2.IMWRITE_JPEG_QUALITY,80])
            if ok:
                m=CompressedImage()
                m.header.stamp=now.to_msg()
                m.format="jpeg"
                m.data=jpg.tobytes()
                pub.publish(m)
    node.create_timer(.1,publish)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    if sys.argv[1:] == ["--live"]:
        preview()
    else:
        render(Path(sys.argv[1]))
