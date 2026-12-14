"""compare.png: the redraw (overview.png) over the original (docs/paper/overview.png), the original in red and
the redraw in blue, so what matches is dark and every difference shows in colour. Plotting only."""
import os

import numpy as np
from PIL import Image

from assets import ORIGINAL, on_white

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    a = np.asarray(on_white(ORIGINAL).convert("L")).astype(float)
    b = np.asarray(Image.open(os.path.join(HERE, "overview.png")).convert("L").resize(a.shape[::-1])).astype(float)
    out = np.stack([b, np.minimum(a, b), a], axis=2)   # ink only in the original: blue-ish, only in the redraw: red-ish
    Image.fromarray(out.astype(np.uint8)).save(os.path.join(HERE, "compare.png"))
    print("wrote", os.path.join(HERE, "compare.png"), "mean abs difference", round(float(np.abs(a - b).mean()), 2))


if __name__ == "__main__":
    main()
