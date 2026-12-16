# Animations of the TCPS paper

One file per figure and simulator, named after the figure's number and its LaTeX label.
CommonRoad animations show the Frenetix run, BeamNG.tech ones the AI driver following the same plan.

| File | Figure |
|---|---|
| `fig01_working-example_commonroad.gif` | Fig. 1, the overtake of Listing 1 (unchanged from HSCC) |
| `fig01_working-example_beamng.gif`, `.mp4` | the plan of Fig. 1 in BeamNG.tech |
| `fig04_unknown_commonroad.gif` | Fig. 4, the behaviour that satisfies the overtake without being one (unchanged from HSCC) |
| `fig06_asp-model-frames.gif` | Fig. 6, every time step of the ASP plan of the running example (Listing 2) |
| `fig09_var_a_commonroad.gif` | Fig. 9, top row: Scenario 5, plan 0001 of the diversity strategy |
| `fig09_var_b_commonroad.gif` | Fig. 9, middle row: plan 0007 |
| `fig09_var_c_commonroad.gif` | Fig. 9, bottom row: plan 0008 |
| `fig09_var_{a,b,c}_beamng.gif`, `.mp4` | the same three plans in BeamNG.tech, the side view of Fig. 9 |

The GIFs are small previews at 5 frames per second. The MP4 files are the full BeamNG.tech frames at real-time speed.

To reproduce them from the saved runs, run

    bash paper_journal/animations/reproduce_animations.sh

The script only plots. It records BeamNG.tech frames only when they are missing (or with `FRESH=1`), which
needs BeamNG.tech. `animate_commonroad.py` draws the CommonRoad animations in the style of Fig. 9.
