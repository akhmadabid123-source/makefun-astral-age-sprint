"""make.fun entrypoint: hand in the video's keyframe sheet.

Copies keyframes.jpg (the 8-still sheet of video.mp4, built by
generate_video.py) to /output/entry.png and prints that path.
Standard library only; no network, no secrets.
"""

import os
import shutil

out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
shutil.copyfile(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg"),
    out,
)
print(out)
