"""Shared chart style: one palette, recessive chrome, takeaway-style titles.

Colours follow a validated categorical order (blue, orange, aqua ...). A single
series always uses blue. Text uses neutral inks, never the series colour.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"

BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
SERIES = [BLUE, ORANGE, AQUA]

# single-hue ramp (blue) for the confusion matrix
BLUE_LIGHT = "#cce3fd"
BLUE_DARK = "#0e3d7e"


def apply_style():
    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Liberation Sans"],
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK_2,
            "xtick.color": INK_2,
            "ytick.color": INK_2,
            "axes.edgecolor": AXIS,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "axes.axisbelow": True,
            "lines.linewidth": 2,
        }
    )


def titled(ax, title, subtitle=None):
    """Left-aligned takeaway headline + grey subtitle above the axes."""
    ax.text(0, 1.14, title, transform=ax.transAxes, fontsize=14, fontweight="bold",
            color=INK, va="bottom", ha="left")
    if subtitle:
        ax.text(0, 1.05, subtitle, transform=ax.transAxes, fontsize=10,
                color=INK_2, va="bottom", ha="left")


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
