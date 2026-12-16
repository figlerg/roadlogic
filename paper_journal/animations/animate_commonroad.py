"""CommonRoad animations of the three Fig. 9 runs, in the style of the figure. Plotting only, reads the saved
executed scenarios of paper_journal/benchmark/out/exp_005_conf40k and never simulates.

    python paper_journal/animations/animate_commonroad.py [--out <folder>]

Each frame is the Fig. 9 plot (fig08_variability/traces.py --variant b) cut at one time step: the cars at that
step, the boxes of every earlier second, the t_1, t_2 labels of the plan. One frame every 0.2 s, played at
real-time speed. Writes fig09_var_{a,b,c}_commonroad.gif, a to c being the rows of Fig. 9 from the top.
"""
import argparse
import os
import subprocess
import sys
import tempfile
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIG09 = os.path.join(ROOT, "paper_journal", "fig08_variability")
sys.path[:0] = [FIG09, os.path.join(ROOT, "paper_journal", "plots")]
ROWS = dict(zip("abc", ["0001", "0007", "0008"]))   # row of Fig. 9 -> plan, as traces.PLANS
FRAME_EVERY = 2                                     # steps of 0.1 s
GIF_WIDTH = 900


def animate(plan, out_gif):
    import traces
    import hscc_trace_plot as P
    from commonroad.common.file_reader import XMLFileReader
    run = os.path.join(traces.RUNS, f"scenario_{plan}", "simulation_00001")
    with tempfile.TemporaryDirectory() as tmp:
        _, problems = XMLFileReader(traces.relabelled(os.path.join(run, "scenario.xml"), tmp)).open()
        executed, _ = XMLFileReader(traces.relabelled(os.path.join(run, "executed_scenario.xml"), tmp)).open()
        last = max(s.time_step for o in executed.obstacles for s in o.prediction.trajectory.state_list)
        steps = list(range(0, last + 1, FRAME_EVERY))
        for i, t in enumerate(steps):
            history = list(range(traces.STEP_EVERY, t, traces.STEP_EVERY))
            P.visualize_the_scenario(executed, problems, os.path.join(tmp, f"step_{i:04d}.png"), t, history)
        palette = (f"scale={GIF_WIDTH}:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];"
                   "[b][p]paletteuse=dither=none")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(10 // FRAME_EVERY),
                        "-pattern_type", "glob", "-i", os.path.join(tmp, "step_*.png"),
                        "-filter_complex", palette, "-loop", "0", out_gif], check=True)
    return out_gif


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args()
    warnings.simplefilter("ignore")
    import traces
    import hscc_trace_plot as P
    import matplotlib.pyplot as plt
    from plot_config import latex_fonts
    plt.rcParams.update({**latex_fonts(), "font.size": 9, "savefig.dpi": 150})
    P.XLIM = traces.XLIM
    P.GOAL_STYLE = "label"
    for row, plan in ROWS.items():
        print("wrote", animate(plan, os.path.join(a.out, f"fig09_var_{row}_commonroad.gif")), flush=True)


if __name__ == "__main__":
    main()
