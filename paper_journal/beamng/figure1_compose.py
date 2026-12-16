"""The BeamNG part of Figure 1 and its videos, from the frames of figure1_shot.py. Plotting only, it never
starts BeamNG.

    python paper_journal/beamng/figure1_compose.py [--frames <folder>/side] [--out <folder>]

Writes into --out:
    beamng_overtake.png         step 30 (3.0 s, v1 in the left lane behind v2), cropped to CROP
    beamng_overtake_beside.png  step 36 (3.6 s, v1 half beside v2), cropped the same way
    beamng_overtake.mp4   the whole run, uncropped, at real-time speed (10 frames per second)
    beamng_overtake.gif   the same cropped like the PNG, 640 px wide at 5 frames per second, for the link in the paper.
                          The moving ground texture makes every frame different, so a full-size GIF is 40 MB
The PNG is a plain crop of a frame, so it is identical to the pixel whenever the frames are.
"""
import argparse
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "paper_journal", "beamng", "figure1")
STILLS = {"beamng_overtake.png": 30, "beamng_overtake_beside.png": 36}   # file -> recorded step
CROP = (250, 120, 1850, 520)        # left, top, right, bottom of a 2000x600 side frame, 4:1
FPS = 10                            # one frame per recorded step of 0.1 s
GIF_WIDTH = 640
GIF_FPS = 5


def still(frames, out, name, step, crop=CROP):
    from PIL import Image
    path = os.path.join(out, name)
    Image.open(os.path.join(frames, f"step_{step:04d}.png")).convert("RGB").crop(crop).save(path)
    return path


def videos(frames, out, fps=FPS, gif_width=GIF_WIDTH, gif_fps=GIF_FPS, crop=CROP, name="beamng_overtake"):
    pattern = ["-framerate", str(fps), "-pattern_type", "glob", "-i", os.path.join(frames, "step_*.png")]
    mp4 = os.path.join(out, f"{name}.mp4")
    gif = os.path.join(out, f"{name}.gif")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *pattern, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", mp4], check=True)
    left, top, right, bottom = crop
    palette = (f"fps={gif_fps},crop={right - left}:{bottom - top}:{left}:{top},scale={gif_width}:-1:flags=lanczos,"
               "split[a][b];[a]palettegen=max_colors=48:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *pattern, "-filter_complex", palette, "-loop", "0", gif],
                   check=True)
    return mp4, gif


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frames", default=os.path.join(HERE, "side"))
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    stills = [still(a.frames, a.out, name, step) for name, step in STILLS.items()]
    for path in (*stills, *videos(a.frames, a.out)):
        print("wrote", path)


if __name__ == "__main__":
    main()
