"""Draw the appendix figures from the workbook-derived sharing and collection matrices."""

import argparse
import csv
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter


def load_matrix(path):
    with path.open(newline="") as stream:
        reader = csv.reader(stream)
        _, *apps = next(reader)
        labels, counts = [], []
        for label, *values in reader:
            labels.append(label)
            counts.append([int(value) for value in values])
    return apps, labels, np.array(counts).T


def draw(source, destination, activity):
    app_categories, labels, counts = load_matrix(source)
    totals = counts.sum(axis=1)
    fractions = counts / totals[:, None]
    nrows, ncols = counts.shape

    # The journal template has a 164.6 mm text block. Use points to lay
    # out the figure at its actual print size, including the row totals.
    width, height = 164.6 * 72 / 25.4, 526
    left, right, bottom, top = 88, 34, 39, 124
    fig = plt.figure(figsize=(width / 72, height / 72))
    ax = fig.add_axes([left / width, bottom / height,
                       (width - left - right) / width, (height - top - bottom) / height])
    scale = mpl.colors.Normalize(0, 0.70)
    cmap = mpl.colormaps["Blues"]
    mesh = ax.pcolormesh(fractions, cmap=cmap, norm=scale, edgecolors="white", linewidth=0.4)
    ax.set(xlim=(0, ncols), ylim=(nrows, 0))
    ax.set_xticks(np.arange(ncols) + 0.5, labels, fontsize=8.5, rotation=68,
                  rotation_mode="anchor", ha="left", va="center")
    ax.xaxis.tick_top()
    display_names = [app.replace("_AND_", " & ").replace("_", " ").capitalize()
                     for app in app_categories]
    ax.set_yticks(np.arange(nrows) + 0.5, display_names, fontsize=8.5)
    ax.tick_params(length=0, pad=3)
    ax.spines[:].set_visible(False)

    for (row, col), count in np.ndenumerate(counts):
        red, green, blue, _ = cmap(scale(fractions[row, col]))
        linear = ((np.array([red, green, blue]) + 0.055) / 1.055) ** 2.4
        luminance = linear @ [0.2126, 0.7152, 0.0722]
        ax.text(col + 0.5, row + 0.5, str(count), ha="center", va="center",
                fontsize=8.5, color="white" if luminance < 0.18 else "#101820")

    ax.text(-0.013, 1.014, "App category", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=8.5, weight="bold")
    total_x = (width - 13.5) / width
    fig.text(total_x, (height - top + 5) / height, "Total", ha="center",
             fontsize=8.5, weight="bold")
    for row, total in enumerate(totals):
        y = (height - top - (row + 0.5) * (height - top - bottom) / nrows) / height
        fig.text(total_x, y, str(total), ha="center", va="center",
                 fontsize=8.5, weight="bold")

    fig.text(0.005, 18 / height, "Share of row total", va="center", fontsize=8.5)
    bar_ax = fig.add_axes([left / width, 16 / height, (width - left - right) / width, 5 / height])
    bar = fig.colorbar(mesh, cax=bar_ax, orientation="horizontal",
                       ticks=np.arange(8) / 10, format=PercentFormatter(1, decimals=0))
    bar.solids.set_rasterized(False)
    bar.solids.set_edgecolor("face")
    bar.outline.set_visible(False)
    bar.ax.tick_params(labelsize=8, length=2, pad=2)
    fig.savefig(destination, metadata={"CreationDate": None, "Title": f"Candidate {activity} omissions"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_directory", type=Path, help="directory for Figure4.pdf and Figure5.pdf")
    args = parser.parse_args()
    args.output_directory.mkdir(parents=True, exist_ok=True)
    mpl.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    for number, activity in [(4, "sharing"), (5, "collection")]:
        draw(Path(__file__).with_name(f"{activity}.csv"),
             args.output_directory / f"Figure{number}.pdf", activity)
