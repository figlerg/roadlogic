"""The two pictures inside the overview, cut from their sources. Plotting only.

    python paper_journal/overview/assets.py

commonroad_trace.png  the CommonRoad plot of the original overview, cut out of docs/paper/overview.png
                      (the plot behind it is the HSCC working example, paper/bckp/01_overtake_*.xml)
beamng.png            the BeamNG frame of Figure 1 at step 36 (paper_journal/beamng/figure1/side), cut to the cars
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ORIGINAL = os.path.join(ROOT, "docs", "paper", "overview.png")
FRAME = os.path.join(ROOT, "paper_journal", "beamng", "figure1", "side", "step_0036.png")
TRACE_BOX = (3000, 770, 4000, 994)      # in the original's pixels, above the monitor arrow
BEAMNG_BOX = (540, 180, 1180, 380)      # in the 2000x600 side frame, the two cars


def on_white(path):
    im = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", im.size, "white")
    bg.alpha_composite(im)
    return bg.convert("RGB")


def main():
    on_white(ORIGINAL).crop(TRACE_BOX).save(os.path.join(HERE, "commonroad_trace.png"))
    Image.open(FRAME).convert("RGB").crop(BEAMNG_BOX).save(os.path.join(HERE, "beamng.png"))
    print("wrote", os.path.join(HERE, "commonroad_trace.png"), os.path.join(HERE, "beamng.png"))


if __name__ == "__main__":
    main()
