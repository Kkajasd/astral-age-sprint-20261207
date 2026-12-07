#!/usr/bin/env python3
"""Make the Astral Age Sprint pilot video from 8 original stills.

Each still is an original image generated for this entry (see shots/).
The program animates every still with a slow Ken Burns zoom/pan,
crossfades between shots, and synthesizes an original synth-pad drone
with ffmpeg sine sources (no borrowed music). Output: video.mp4,
1080x1920, 30 fps, ~57 s, H.264 + AAC.

Also writes keyframes.jpg with the exact commands from competition.yaml.
Run from the repository root:  python3 make_video.py
Requires: ffmpeg / ffprobe 8.x on PATH.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS_DIR = os.path.join(HERE, "shots")
WORK = os.path.join(HERE, ".video-work")
FPS = 30
SEG = 8.0            # seconds per shot
XFADE = 1.0          # crossfade seconds
N = 8

SHOTS = [
    "shot1-traveller-ridge.webp",
    "shot2-crystal-staff.webp",
    "shot3-chrome-temple.webp",
    "shot4-light-bridge.webp",
    "shot5-star-moth.webp",
    "shot6-sigil-circle.webp",
    "shot7-portal.webp",
    "shot8-traveller-returns.webp",
]


def run(cmd, **kw):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def main():
    os.makedirs(WORK, exist_ok=True)
    for name in SHOTS:
        path = os.path.join(SHOTS_DIR, name)
        assert os.path.exists(path), f"missing still: {path}"

    # 1. One animated segment per still (alternate zoom in / zoom out).
    seg_files = []
    for i, name in enumerate(SHOTS):
        src = os.path.join(SHOTS_DIR, name)
        seg = os.path.join(WORK, f"seg{i}.mp4")
        seg_files.append(seg)
        if os.path.exists(seg) and os.path.getsize(seg) > 10000:
            print(f"segment {i} exists, skipping")
            continue
        if i % 2 == 0:  # slow zoom in
            zoom = "min(zoom+0.00045,1.12)"
        else:           # slow zoom out
            zoom = "max(1.12-0.00045*on,1.0)"
        vf = (
            "scale=2160:3840,"
            f"zoompan=z='{zoom}':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            ":s=1080x1920:fps=30"
        )
        run([
            "ffmpeg", "-v", "error", "-y",
            "-loop", "1", "-framerate", str(FPS), "-i", src,
            "-vf", vf, "-t", str(SEG),
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-an", seg,
        ])

    # 2. Crossfade the 8 segments into one video stream.
    inputs = []
    for seg in seg_files:
        inputs += ["-i", seg]
    filt = ""
    last = "0:v"
    offset = SEG - XFADE
    for i in range(1, N):
        out = f"xf{i}" if i < N - 1 else "vout"
        filt += (
            f"[{last}][{i}:v]xfade=transition=fade:duration={XFADE}"
            f":offset={offset:.1f}[{out}];"
        )
        last = out
        offset += SEG - XFADE
    total = N * SEG - (N - 1) * XFADE
    print(f"video duration: {total:.1f}s")

    # 3. Original synth-pad audio: A-minor add9 drone + slow shimmer.
    # Video inputs occupy indices 0..7, so the 7 sine inputs are 8..14.
    audio_filt = (
        "[8:a][9:a][10:a][11:a][12:a][13:a][14:a]"
        "amix=inputs=7:normalize=1,"
        "tremolo=f=0.1:d=0.4,lowpass=f=2400,afade=t=in:st=0:d=4,"
        f"afade=t=out:st={total - 5:.1f}:d=5,volume=0.8[aout]"
    )
    sines = ["55", "110", "220", "261.63", "329.63", "493.88", "880"]
    audio_inputs = []
    for freq in sines:
        audio_inputs += ["-f", "lavfi", "-i",
                         f"sine=frequency={freq}:duration={total + 1}"]

    out_mp4 = os.path.join(HERE, "video.mp4")
    run([
        "ffmpeg", "-v", "error", "-y",
        *inputs, *audio_inputs,
        "-filter_complex", filt.rstrip(";") + ";" + audio_filt,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        out_mp4,
    ])

    # 4. Keyframes sheet with the EXACT commands from competition.yaml.
    import shutil
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", out_mp4],
        capture_output=True, text=True, check=True)
    dur = probe.stdout.strip()
    print("video.mp4 duration:", dur)
    for i in range(8):
        t = subprocess.run(
            ["awk", "-v", f"i={i}", "-v", f"d={dur}",
             "BEGIN { printf \"%.3f\", (i + 0.5) * d / 8 }"],
            capture_output=True, text=True, check=True).stdout.strip()
        run([
            "ffmpeg", "-v", "error", "-y", "-ss", t, "-i", out_mp4,
            "-frames:v", "1",
            "-vf", "scale=248:441:force_original_aspect_ratio=decrease,"
                  "pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
            os.path.join(WORK, f"still-{i}.png"),
        ])
    run([
        "ffmpeg", "-v", "error", "-y",
        "-i", os.path.join(WORK, "still-%d.png"),
        "-vf", "tile=4x2:padding=4:color=black",
        "-frames:v", "1", "-q:v", "3",
        os.path.join(HERE, "keyframes.jpg"),
    ])
    print("done:", out_mp4, os.path.join(HERE, "keyframes.jpg"))


if __name__ == "__main__":
    main()
