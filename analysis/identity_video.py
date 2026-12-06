"""Make a blind reveal followed by three synchronised, labelled controller views."""
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np


def label(image, text, xy, size=.55, color=(240,245,242)):
    cv2.putText(image, text, xy, cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)


def make_video(batch):
    methods = ("largest", "shirt", "shirt-pants")
    folders = [batch/f"swap-same-shirt-left-{m}" for m in methods]
    frames, decisions, results = [], [], []
    for folder in folders:
        with (folder/"frames.csv").open() as f:
            frames.append(list(csv.DictReader(f)))
        decisions.append([json.loads(line) for line in (folder/"candidates.jsonl").read_text().splitlines()])
        results.append(json.loads((folder/"result.json").read_text()))
    caps = [cv2.VideoCapture(str(f/"demo.mp4")) for f in folders]
    fps = caps[0].get(cv2.CAP_PROP_FPS)
    out = cv2.VideoWriter(str(batch/"blind-reveal.mp4"),cv2.VideoWriter_fourcc(*"avc1"),fps,(960,448))
    reveal = next(i for i,r in enumerate(frames[0]) if float(r["t"])>=4.32 and r["actor"]=="B")
    background = (38,48,45)
    for i,r0 in enumerate(frames[0]):
        cams = [cap.read()[1][:320].copy() for cap in caps]
        if i==14:
            target = cams[2].copy()
        if i==reveal:
            quiz = np.full((448,960,3),background,np.uint8)
            label(quiz,"Who would you follow?",(32,35),.9)
            quiz[55:375,84:404] = target
            quiz[55:375,550:870] = cams[2]
            label(quiz,"A during warm-up",(84,400),.65)
            label(quiz,"First visible person after loss",(550,400),.65)
            label(quiz,"Follow now, or wait for more evidence?",(255,435),.65)
            cv2.imwrite(str(batch/"blind-prompt.png"),quiz)
            for _ in range(round(3*fps)):
                out.write(quiz)
        canvas = np.full((448,960,3),background,np.uint8)
        for j,(cam,method) in enumerate(zip(cams,methods)):
            row, decision = frames[j][i], decisions[j][i]
            for c in decision["candidates"]:
                x1,y1,x2,y2=c["box"]
                chosen=c["id"]==decision["selected"]
                color=(65,225,95) if chosen else (135,177,220)
                cv2.rectangle(cam,(x1,y1),(x2,y2),color,2 if chosen else 1)
            col=j*320
            canvas[55:375,col:col+320]=cam
            label(canvas,method,(col+10,44),.65)
            label(canvas,row["state"]+"  /  "+decision["reason"],(col+8,400),.48)
            if i>=reveal:
                label(canvas,"Selected (evaluator): "+row["actor"],(col+8,425),.48)
                if decision["candidates"]:
                    key = "area" if method == "largest" else "score"
                    lead = max(decision["candidates"], key=lambda c: c[key])
                    evidence = (f'Largest: {lead["area"]:.0f} px^2' if key == "area" else
                                f'Top: shirt {lead["shirt"]:.2f}   pants {lead["pants"]:.2f}')
                    label(canvas,evidence,(col+8,443),.45)
        label(canvas,f'Same shirt, different trousers   |   simulation {float(r0["t"]):.2f} s',(9,17),.47)
        out.write(canvas)
    card=np.full((448,960,3),background,np.uint8)
    label(card,"Same-shirt left exit",(40,70),.95)
    for i,r in enumerate(results):
        text=f'{r["policy"]}     {r["outcome"].upper()}'
        if r["delay_s"] is not None:
            text+=f'     +{r["delay_s"]:.2f} s'
        label(card,text,(90,155+75*i),.84)
    for _ in range(round(2*fps)):
        out.write(card)
    with (batch/"summary.csv").open() as f:
        totals = list(csv.DictReader(f))
    overview=np.full((448,960,3),background,np.uint8)
    label(overview,"All 18 swap trials",(45,75),1.0)
    label(overview,"Selector                   Correct        Wrong        Unconfirmed",(47,150),.72)
    for i,r in enumerate(totals):
        y=215+64*i
        label(overview,r["method"],(48,y),.78)
        for x,field in [(370,"correct"),(555,"wrong"),(760,"unconfirmed")]:
            label(overview,r[field]+"/6",(x,y),.78)
    for _ in range(round(2.5*fps)):
        out.write(overview)
    out.release()
    for cap in caps:
        cap.release()


if __name__ == "__main__":
    make_video(Path(sys.argv[1]))
