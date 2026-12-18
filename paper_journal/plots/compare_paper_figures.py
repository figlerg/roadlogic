"""The HSCC paper's benchmark figures (Fig. 5 and Fig. 8), drawn three times with the same plot code:
from the paper's runs, from the benchmark rerun on the current code with the paper's settings, and
from the rerun with the current defaults.

    python paper_journal/plots/compare_paper_figures.py

Reads experiments_src/<exp>/out/ (the paper, only read) and paper_journal/benchmark/out/<exp>/ (the
rerun, run_benchmark.py). Stages each source in the input format of vis_success_rates.py, a summary
log per experiment and a times.jsonl per experiment, under paper_journal/plots/compare/<source>/, and
writes the figures there as PDF and PNG.

The planning times compare directly, the paper and the rerun ran on the same machine. The rerun ran 3
experiments at a time with 3 simulations each, the paper one simulation at a time, so the execution,
instrumentation and monitoring times are not comparable. The rerun reuses the paper's sampled
instances for the variability experiments, so it has no sampling step.
"""
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PAPER = os.path.join(ROOT, "experiments_src")
RERUN = os.path.join(ROOT, "paper_journal", "benchmark", "out")
OUT = os.path.join(HERE, "compare")
EXPS = [f"exp_00{i}" for i in range(1, 8)] + [f"exp_00{i}_b" for i in range(1, 8)]
STEPS = {"simulate": "execute-all-scenarios", "metrics": "compute-metrics", "monitor": "generate-summary"}


def stage_paper(folder):
    for exp in EXPS:
        src = os.path.join(PAPER, exp, "out")
        if os.path.exists(os.path.join(src, "cr_simulations", "summary_log.json")):
            shutil.copy(os.path.join(src, "cr_simulations", "summary_log.json"), os.path.join(folder, "logs", f"{exp}.json"))
            os.makedirs(os.path.join(folder, "times", exp, "out"), exist_ok=True)
            shutil.copy(os.path.join(src, "times.jsonl"), os.path.join(folder, "times", exp, "out", "times.jsonl"))


def stage_rerun(folder, config):
    for exp in EXPS:
        out = os.path.join(RERUN, exp)
        summary = os.path.join(out, f"sim_{config}", "summary_log.json")
        times_file = os.path.join(out, "times.json")
        if not (os.path.exists(summary) and os.path.exists(times_file)):
            continue
        shutil.copy(summary, os.path.join(folder, "logs", f"{exp}.json"))
        times = json.load(open(times_file))
        plan_step = "variability_experiments" if exp.endswith("_b") else "generate-osc-scenarios"
        rows = [{"step": plan_step, "seconds": times["plan"]}]
        rows += [{"step": step, "seconds": times[f"{config}_{key}"]} for key, step in STEPS.items()
                 if f"{config}_{key}" in times]
        os.makedirs(os.path.join(folder, "times", exp, "out"), exist_ok=True)
        with open(os.path.join(folder, "times", exp, "out", "times.jsonl"), "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))


BEAMNG = os.path.join(ROOT, "paper_journal", "beamng")
# later files override earlier ones plan by plan: the base runs of the two swapped-in examples (swap_base) and the
# refined runs on the pure specs (refined_pure, same experiment names as variability) come last
BEAMNG_RESULTS = {"": ["beamng_2026-12-10_plain.jsonl", "beamng_2026-12-10_variability.jsonl",
                       "beamng_2026-12-10_swap_base.jsonl", "beamng_2026-12-10_refined_pure.jsonl"],
                  "rise": ["beamng_2026-12-10_rise.jsonl"], "conf40k": ["beamng_2026-12-10_conf40k.jsonl"]}


def beamng_seconds(suffix):
    """Seconds per experiment in BeamNG, the sum over its plans. A plan run again (a restart) counts once,
    with its last time. BeamNG's time covers driving and monitoring together."""
    per_plan = {}
    for name in BEAMNG_RESULTS[suffix]:
        for line in open(os.path.join(BEAMNG, name)):
            r = json.loads(line)
            per_plan.setdefault(r["experiment"], {}).update(r.get("seconds", {}))
    return {exp: sum(s.values()) for exp, s in per_plan.items()}


IDLE = os.path.join(ROOT, "paper_journal", "benchmark", "out_idle")   # overnight_2026-12-14b.sh
JUDGE_TIMES = os.path.join(BEAMNG, "judge_times.json")   # BeamNG's metrics and monitor, timed afterwards
TUNED = os.path.join(ROOT, "paper_journal", "tuning", "C", "out")
# the new examples, staged after the seven of HSCC as exp_008 .. exp_014 so the figures number them on
from plot_config import NEW_EXAMPLES, REFINED_PURE, TUNED_EXAMPLES  # noqa: E402
NEW = [(name, TUNED if name in TUNED_EXAMPLES else RERUN, label.replace("_", "\\_")) for name, label in NEW_EXAMPLES]
REFINED = os.path.join(ROOT, "paper_journal", "benchmark", REFINED_PURE)
NEW_NAMES = {f"exp_{i:03d}": label for i, (_, _, label) in enumerate(NEW, 8)}
OLD_NAMES = ["Follow", "Overtake", "Overtake + 3rd actor", "Overtake + fixed lane", "Overtake + obstacle", "Change lane",
             "Dodge obstacle"]
# a feedback plan set is staged as exp_00k_f, labelled 00k-f and "(feedback)"
FEEDBACK_NAMES = {f"exp_00{i}_f": f"{name} (feedback)" for i, name in enumerate(OLD_NAMES, 1)}


def stage_journal(folder, simulator, suffix="", with_new=False):
    """The current runs in the input format of vis_success_rates.py. simulator: default (Frenetix) or beamng.
    suffix: "" for the base and variability experiments, or a feedback plan set (rise, conf40k), staged as
    exp_00k_f. with_new: the seven new examples too, as exp_008 .. exp_014."""
    beamng = beamng_seconds(suffix) if simulator == "beamng" else {}
    judged = json.load(open(JUDGE_TIMES)) if simulator == "beamng" and os.path.exists(JUDGE_TIMES) else {}
    exps = EXPS if not suffix else [f"exp_00{i}_{suffix}" for i in range(1, 8)]
    # the refined runs (exp_00k_b) from the pure specs once they are simulated there
    pick = lambda exp: REFINED if exp.endswith("_b") and os.path.exists(
        os.path.join(REFINED, exp, f"sim_{simulator}", "summary_log.json")) else RERUN
    folders = [(exp, os.path.join(pick(exp), exp), None) for exp in exps]
    if with_new:
        folders += [(exp, os.path.join(base, exp), f"exp_{i:03d}") for i, (exp, base, _) in enumerate(NEW, 8)]
    for exp, out, staged in folders:
        summary = os.path.join(out, f"sim_{simulator}", "summary_log.json")
        # the base runs' times come from the idle rerun (one simulation at a time, nothing else on the machine)
        # when there is one, the outcomes stay those of the runs the other figures use
        idle = os.path.join(IDLE, exp, "times.json")
        times_file = idle if not suffix and os.path.exists(idle) else os.path.join(out, "times.json")
        if not (os.path.exists(summary) and os.path.exists(times_file)):
            continue
        staged = staged or (exp.replace(f"_{suffix}", "_f") if suffix else exp)
        shutil.copy(summary, os.path.join(folder, "logs", f"{staged}.json"))
        times = json.load(open(times_file))
        plan_step = "variability_experiments" if staged.endswith(("_b", "_f")) else "generate-osc-scenarios"
        rows = [{"step": plan_step, "seconds": times["plan"]}]
        if simulator == "beamng":
            rows.append({"step": "execute-all-scenarios", "seconds": beamng.get(exp, 0)})
            if exp in judged:
                rows += [{"step": "compute-metrics", "seconds": judged[exp]["metrics"]},
                         {"step": "generate-summary", "seconds": judged[exp]["monitor"]}]
        else:
            rows += [{"step": step, "seconds": times[f"{simulator}_{key}"]} for key, step in STEPS.items()
                     if f"{simulator}_{key}" in times]
        os.makedirs(os.path.join(folder, "times", staged, "out"), exist_ok=True)
        with open(os.path.join(folder, "times", staged, "out", "times.jsonl"), "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))


def total_seconds(folder, pattern):
    """The longest total time of one experiment in a staged source, for a common time axis."""
    import glob
    totals = [sum(json.loads(l)["seconds"] for l in open(f) if json.loads(l)["step"] != "compute similarity")
              for f in glob.glob(os.path.join(folder, "times", pattern, "out", "times.jsonl"))]
    return max(totals, default=0)


from plot_config import COLUMN_IN  # noqa: E402  TCPS column width in inches


def draw(folder, split_deviated, time_ymax, journal=False, names=None):
    """journal: own time axis per figure, the TCPS column width, the journal's outcome names, collisions
    hatched, and the variability figure a second time with a log time axis."""
    script = os.path.join(HERE, "vis_success_rates.py")
    logs = os.path.join(folder, "logs")
    figures = [("vanilla_combined", "exp_0[0-9][0-9].json", "combined", []),
               ("fig8_variability_combined_outcome", "exp_*_[bf].json", "combined_outcome", [])]
    if journal:
        figures.append(("fig8_variability_combined_outcome_log", "exp_*_[bf].json", "combined_outcome", ["--time-log"]))
    for name, pattern, mode, extra in figures:
        import glob
        if not glob.glob(os.path.join(logs, pattern)):
            continue
        pdf = os.path.join(folder, f"{name}.pdf")
        pattern_dir = "exp_00?_b" if "[bf]" in pattern else "exp_00?"
        cmd = [sys.executable, script, "--pattern", os.path.join(logs, pattern), "--mode", mode,
               "--times-root", os.path.join(folder, "times"), "--out", pdf]
        cmd += ["--width", f"{COLUMN_IN:.3f}", "--journal-labels", "--split-collided"] + extra if journal else \
            ["--width", "5.5", "--time-ymax", str(time_ymax[pattern_dir])]
        if split_deviated:
            cmd.append("--split-deviated")
        if names:
            cmd += ["--names", json.dumps(names)]
        subprocess.run(cmd, check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
        # the PNG for viewing, rendered from the PDF at a readable resolution
        subprocess.run(["pdftoppm", "-png", "-r", "220", "-singlefile", pdf, pdf[:-4]], check=True)


def main():
    sources = [("paper", None), ("rerun_paper_settings", "paper"), ("rerun_defaults", "default")]
    for name, config in sources:
        folder = os.path.join(OUT, name)
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(os.path.join(folder, "logs"))
        stage_paper(folder) if config is None else stage_rerun(folder, config)
    # the same time axis in all three versions of a figure
    time_ymax = {p: max(total_seconds(os.path.join(OUT, name), p) for name, _ in sources) for p in ("exp_00?", "exp_00?_b")}
    for name, config in sources:
        draw(os.path.join(OUT, name), split_deviated=config == "default", time_ymax=time_ymax)
        print("wrote", os.path.join(OUT, name))
    # the journal's version of the current results: the defaults, on their own axes
    journal = os.path.join(OUT, "journal")
    shutil.rmtree(journal, ignore_errors=True)
    shutil.copytree(os.path.join(OUT, "rerun_defaults"), journal)
    draw(journal, split_deviated=True, time_ymax=None, journal=True)
    print("wrote", journal)
    # the same journal figures for BeamNG, and for the feedback plan sets (variability figure only)
    # all 14 examples in the base pipeline figure, HSCC's seven and the new ones
    for name, simulator in [("journal_all", "default"), ("journal_all_beamng", "beamng")]:
        folder = os.path.join(OUT, name)
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(os.path.join(folder, "logs"))
        stage_journal(folder, simulator, with_new=True)
        for f in glob.glob(os.path.join(folder, "logs", "exp_*_b.json")):
            os.remove(f)
        draw(folder, split_deviated=True, time_ymax=None, journal=True, names=NEW_NAMES)
        print("wrote", folder)
    for name, simulator, suffix in [("journal_beamng", "beamng", ""),
                                    ("journal_feedback", "default", "rise"),
                                    ("journal_feedback_beamng", "beamng", "rise"),
                                    ("journal_feedback_conf40k", "default", "conf40k"),
                                    ("journal_feedback_conf40k_beamng", "beamng", "conf40k")]:
        folder = os.path.join(OUT, name)
        shutil.rmtree(folder, ignore_errors=True)
        os.makedirs(os.path.join(folder, "logs"))
        stage_journal(folder, simulator, suffix)
        draw(folder, split_deviated=True, time_ymax=None, journal=True, names=FEEDBACK_NAMES)
        print("wrote", folder)


if __name__ == "__main__":
    main()
