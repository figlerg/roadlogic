"""The BeamNG stills of the new Fig. 8, cut from the frames of the BeamNG runs (beamng_<plan>/side/step_NNNN.png,
recorded by shots.sh). Plotting only.

    python paper_journal/fig08_variability/stills.py

STILLS says which step of which plan and the crop, in pixels of the 2000x600 side frame. The camera follows ego.
Writes beamng_<plan>.png here, a plain crop, so it is identical to the pixel whenever the frames are.
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
# plan: (recorded step, 0.1 s each, crop left, top, right, bottom)
STILLS = {
    "0001": (35, (450, 110, 1450, 450)),
    "0007": (40, (450, 110, 1450, 450)),
    "0008": (45, (450, 110, 1450, 450)),
}


def main():
    for plan, (step, crop) in STILLS.items():
        frame = os.path.join(HERE, f"beamng_{plan}", "side", f"step_{step:04d}.png")
        out = os.path.join(HERE, f"beamng_{plan}.png")
        Image.open(frame).convert("RGB").crop(crop).save(out)
        print("wrote", out)


if __name__ == "__main__":
    main()
