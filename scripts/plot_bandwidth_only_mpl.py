#!/usr/bin/env python3

import argparse
import pathlib
import re

import matplotlib.pyplot as plt
import numpy as np


DDR5_3200_TCK_NS = 0.625
REQUEST_BYTES = 64


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot a normalized bandwidth-only comparison for linear vs interleave."
    )
    parser.add_argument("--linear-stats", required=True, help="Path to the linear stats file.")
    parser.add_argument("--interleave-stats", required=True, help="Path to the interleave stats file.")
    parser.add_argument("--output", required=True, help="Output PDF path.")
    parser.add_argument(
        "--no-value-labels",
        action="store_true",
        help="Disable numeric labels above bars.",
    )
    return parser.parse_args()


def extract_stat(text, name, cast=int):
    match = re.search(rf"\b{name}:\s*([^\n]+)", text)
    if not match:
        raise ValueError(f"Missing stat: {name}")
    return cast(match.group(1))


def extract_bandwidth(stats_path):
    text = pathlib.Path(stats_path).read_text()
    cycles = extract_stat(text, "memory_system_cycles")
    read_hits = extract_stat(text, "read_row_hits_0") + extract_stat(text, "read_row_hits_1")
    read_misses = extract_stat(text, "read_row_misses_0") + extract_stat(text, "read_row_misses_1")
    read_conflicts = extract_stat(text, "read_row_conflicts_0") + extract_stat(text, "read_row_conflicts_1")
    write_hits = extract_stat(text, "write_row_hits_0") + extract_stat(text, "write_row_hits_1")
    write_misses = extract_stat(text, "write_row_misses_0") + extract_stat(text, "write_row_misses_1")
    write_conflicts = extract_stat(text, "write_row_conflicts_0") + extract_stat(text, "write_row_conflicts_1")
    done = read_hits + read_misses + read_conflicts + write_hits + write_misses + write_conflicts
    total_bytes = done * REQUEST_BYTES
    total_seconds = cycles * DDR5_3200_TCK_NS * 1e-9
    return total_bytes / total_seconds / 1e9


def add_value_labels(ax, bars):
    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            height + 0.02,
            f"{height:.2f}",
            ha="center",
            va="bottom",
            fontsize=9,
        )


def style_axis_box(ax):
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.0)
        spine.set_color("#555555")
    ax.tick_params(axis="both", labelsize=10, colors="#333333")
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    args = parse_args()
    linear_bw = extract_bandwidth(args.linear_stats)
    interleave_bw = extract_bandwidth(args.interleave_stats)

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    x = np.arange(1)
    width = 0.28
    linear_color = "#46627e"
    interleave_color = "#c66f49"

    bars_linear = ax.bar(x - width / 2, [1.0], width, color=linear_color, label="Linear")
    bars_interleave = ax.bar(x + width / 2, [interleave_bw / linear_bw], width, color=interleave_color, label="Interleave")

    ax.set_xticks(x, ["Bandwidth"])
    ax.set_ylabel("Normalized")
    ax.set_ylim(0, 1.5)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax.axhline(1.0, color="#888888", linewidth=1.0, linestyle="--")
    style_axis_box(ax)

    legend = ax.legend(
        loc="upper center",
        ncol=2,
        frameon=True,
        facecolor="white",
        edgecolor="#bbbbbb",
        fontsize=9,
    )
    legend.get_frame().set_linewidth(0.8)

    if not args.no_value_labels:
        add_value_labels(ax, bars_linear)
        add_value_labels(ax, bars_interleave)

    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
