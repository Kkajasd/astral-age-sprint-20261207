"""Astral Age Sprint entry: hand in the sheet of stills of our video.

The video (video.mp4) was made by make_video.py in this repository from
8 original stills (shots/) animated with ffmpeg and an original synth-pad
drone. keyframes.jpg is the sheet of 8 stills made from video.mp4 with the
exact commands from competition.yaml. This program just copies that sheet
to the sandbox output directory and prints its path.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "keyframes.jpg")
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT = os.path.join(OUT_DIR, "entry.png")

os.makedirs(OUT_DIR, exist_ok=True)
shutil.copyfile(SRC, OUT)
assert os.path.getsize(OUT) > 0, "copied sheet is empty"
print(OUT)
