"""Shared look for the figures."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# The colours of masonveilleux.com. Figures have no background, so the page shows through.
INK, MUTED, SAND, PINE, CLAY, RUST, LINE = "#1a1f25", "#5d6168", "#f4ede4", "#1f403c", "#f2c6a0", "#b4532a", "#cfc4b5"
plt.rcParams.update({"font.family": ["Work Sans", "DejaVu Sans"], "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK, "figure.facecolor": "none", "axes.facecolor": "none", "savefig.facecolor": "none"})  # fmt: skip


def format_seconds(seconds: float) -> str:
    if seconds < 0.0995:
        return f"{seconds * 1000:.0f} ms"
    return f"{seconds:.2f} s" if seconds < 9.95 else f"{seconds:.0f} s"
