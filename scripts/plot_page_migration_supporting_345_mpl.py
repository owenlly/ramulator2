#!/usr/bin/env python3

import argparse
import csv
import pathlib

import matplotlib.pyplot as plt
import numpy as np


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot supporting row/queue/bank stats for page-migration sweeps."
    )
    parser.add_argument(
        "--summary",
        default="experiments/mapping_compare/stats/page_migration/summary_supporting_345.csv",
        help="CSV generated from page-migration supporting stats.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output PDF path.",
    )
    return parser.parse_args()


def load_rows(path):
    with pathlib.Path(path).open() as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    batches = sorted({int(row["batch"]) for row in rows})
    by_mode = {"linear": {}, "interleave": {}}
    for row in rows:
        mode = row["mapping"]
        batch = int(row["batch"])
        by_mode[mode][batch] = {
            "row_hits": float(row["row_hits"]),
            "row_misses": float(row["row_misses"]),
            "row_conflicts": float(row["row_conflicts"]),
            "read_q": float(row["read_queue_len_sum"]),
            "write_q": float(row["write_queue_len_sum"]),
            "top1": float(row["top1_share"]),
        }
    return batches, by_mode


def row_ratios(stats):
    total = stats["row_hits"] + stats["row_misses"] + stats["row_conflicts"]
    if total == 0:
        return 0.0, 0.0, 0.0
    return (
        stats["row_hits"] / total,
        stats["row_misses"] / total,
        stats["row_conflicts"] / total,
    )


def main():
    args = parse_args()
    batches, by_mode = load_rows(args.summary)

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    fig, axes = plt.subplots(3, 1, figsize=(7.4, 7.2), sharex=True)
    fig.patch.set_facecolor("white")

    x = np.arange(len(batches), dtype=float)
    width = 0.34
    centers = {"linear": x - width / 2, "interleave": x + width / 2}
    mode_colors = {"linear": "#46627e", "interleave": "#c66f49"}
    stack_colors = {
        "hit": "#5aa469",
        "miss": "#f2c14e",
        "conflict": "#d95d39",
        "read_q": "#7aa6d1",
        "write_q": "#b07aa1",
    }

    ax = axes[0]
    for mode in ("linear", "interleave"):
        hit = []
        miss = []
        conflict = []
        for batch in batches:
            h, m, c = row_ratios(by_mode[mode][batch])
            hit.append(h)
            miss.append(m)
            conflict.append(c)
        ax.bar(centers[mode], hit, width, color=stack_colors["hit"], edgecolor="#555555", linewidth=0.5)
        ax.bar(centers[mode], miss, width, bottom=hit, color=stack_colors["miss"], edgecolor="#555555", linewidth=0.5)
        ax.bar(
            centers[mode],
            conflict,
            width,
            bottom=np.array(hit) + np.array(miss),
            color=stack_colors["conflict"],
            edgecolor="#555555",
            linewidth=0.5,
            label=None,
        )
    ax.set_ylabel("Row ratio")
    ax.set_ylim(0, 1)
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.8)

    ax = axes[1]
    for mode in ("linear", "interleave"):
        read_q = [by_mode[mode][batch]["read_q"] for batch in batches]
        write_q = [by_mode[mode][batch]["write_q"] for batch in batches]
        ax.bar(
            centers[mode],
            read_q,
            width,
            color=stack_colors["read_q"],
            edgecolor="#555555",
            linewidth=0.5,
        )
        ax.bar(
            centers[mode],
            write_q,
            width,
            bottom=read_q,
            color=stack_colors["write_q"],
            edgecolor="#555555",
            linewidth=0.5,
        )
    ax.set_ylabel("Queue len sum")
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.8)

    ax = axes[2]
    ax.bar(
        centers["linear"],
        [by_mode["linear"][batch]["top1"] for batch in batches],
        width,
        color=mode_colors["linear"],
        edgecolor="#555555",
        linewidth=0.5,
        label="Linear",
    )
    ax.bar(
        centers["interleave"],
        [by_mode["interleave"][batch]["top1"] for batch in batches],
        width,
        color=mode_colors["interleave"],
        edgecolor="#555555",
        linewidth=0.5,
        label="Interleave",
    )
    ax.set_ylabel("Top1 share")
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.8)

    for ax in axes:
        ax.set_facecolor("white")
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(1.0)
            spine.set_color("#555555")
        ax.tick_params(axis="both", labelsize=10, colors="#333333")

    axes[2].set_xlabel("Batch size")
    axes[2].set_xticks(x, [str(batch) for batch in batches])

    fig.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, facecolor=mode_colors["linear"], edgecolor="#555555"),
            plt.Rectangle((0, 0), 1, 1, facecolor=mode_colors["interleave"], edgecolor="#555555"),
            plt.Rectangle((0, 0), 1, 1, facecolor=stack_colors["hit"], edgecolor="#555555"),
            plt.Rectangle((0, 0), 1, 1, facecolor=stack_colors["miss"], edgecolor="#555555"),
            plt.Rectangle((0, 0), 1, 1, facecolor=stack_colors["conflict"], edgecolor="#555555"),
            plt.Rectangle((0, 0), 1, 1, facecolor=stack_colors["read_q"], edgecolor="#555555"),
            plt.Rectangle((0, 0), 1, 1, facecolor=stack_colors["write_q"], edgecolor="#555555"),
        ],
        labels=[
            "Linear",
            "Interleave",
            "Row hit",
            "Row miss",
            "Row conflict",
            "Read queue",
            "Write queue",
        ],
        loc="upper center",
        ncol=4,
        frameon=True,
        facecolor="white",
        edgecolor="#bbbbbb",
        fontsize=9,
        bbox_to_anchor=(0.5, 0.995),
    )

    fig.tight_layout(rect=(0, 0, 1, 0.93))
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
