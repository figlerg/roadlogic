"""Shared sizes and style of the journal paper's figures (TCPS, acmart acmsmall).

Every figure is made for the paper's column, \\the\\columnwidth = 395.8225pt (printed in the TCPS Overleaf
project). Draw at the final size and include it in LaTeX without scaling (width=\\columnwidth for a full
width figure), so 7 pt in matplotlib is 7 pt in the paper. Not every figure needs the full width: pick a
fraction that suits the content, a small plot stretched to the column only looks empty.

    from plot_config import figsize, paper_style
    paper_style()
    fig, ax = plt.subplots(figsize=figsize(0.6, aspect=0.75))

The paper includes the PDF, the PNG is only for looking at it. Text is set by LaTeX with the fonts of acmart
(Linux Libertine, newtxmath), so labels look like the text around them, and fonts are embedded as Type 1.
ACM's TAPS rejects Type 3 fonts, matplotlib's default for PDF. With usetex, escape LaTeX's special characters
in labels with tex() (an underscore in a label stops the build).
"""
COLUMN_PT = 395.8225                 # \the\columnwidth in the TCPS paper
COLUMN_IN = COLUMN_PT / 72.27        # TeX points per inch
FONT_PT = 7                          # body text of the paper is 10 pt, figure text a little smaller

# the paper's name for the diversity strategy (\diverse), shown in figures instead of the code's "rise0.7"
DIVERSE = "feedback"


# the paper's new examples, 008 to 014 in this order: spec name and the label of the figures and Table 1.
# keep_phase_scope ran from the round C spec (paper_journal/tuning/C), its results are in tuning/C/out
NEW_EXAMPLES = [("keep_duration_phase", "Running example"), ("keep_phase_scope", "Keep, one behavior"),
                ("keep_relational_distance", "Keep on a gap"), ("speed_relative", "Relative speed"),
                ("duration_nested", "Nested durations"), ("one_of_nested", "One_of, both possible"),
                ("one_of_first_impossible", "One_of, first impossible")]
TUNED_EXAMPLES = {"keep_phase_scope"}
# the refined strategy on the pure specs (overnight_2026-12-16b.sh), used for a scenario once its folder is there
REFINED_PURE = "out_refined_pure"


def display(label):
    """A data label as the figures show it."""
    return label.replace("rise0.7", DIVERSE)


# who drove, in every result figure
METHOD_COLOURS = {"HSCC": "#8c8c8c", "Frenetix": "#257de0", "BeamNG": "#f47230",
                  "rise0.7, Frenetix": "#00b894", "rise0.7, BeamNG": "#6a4ce2"}


def figsize(fraction=1.0, aspect=0.62, height=None):
    """(width, height) in inches: `fraction` of the column wide, `aspect` times that high, or `height` inches."""
    width = COLUMN_IN * fraction
    return width, height if height is not None else width * aspect


# the fonts acmart loads (acmart.cls: libertine with type1, newtxmath with libertine)
LATEX_FONTS = r"\usepackage[T1]{fontenc}\usepackage[tt=false,type1=true]{libertine}\usepackage[libertine]{newtxmath}"


def latex_fonts():
    """rcParams for text set by LaTeX in the paper's fonts, with fonts embedded as Type 1 or 42, never Type 3."""
    return {"text.usetex": True, "text.latex.preamble": LATEX_FONTS, "font.family": "serif",
            "pdf.fonttype": 42, "ps.fonttype": 42}


def paper_style(**extra):
    """The matplotlib settings the paper's figures share: the paper's fonts at FONT_PT."""
    import matplotlib.pyplot as plt
    plt.rcParams.update({**latex_fonts(), "font.size": FONT_PT, "axes.titlesize": FONT_PT,
                         "axes.labelsize": FONT_PT, "xtick.labelsize": FONT_PT, "ytick.labelsize": FONT_PT,
                         "legend.fontsize": FONT_PT, "savefig.dpi": 300, **extra})


def tex(text):
    """A plain label made safe for LaTeX."""
    for c in "\\&%$#_{}":
        text = text.replace(c, "\\" + c)
    return text
