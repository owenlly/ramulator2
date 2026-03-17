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
        description="Plot normalized latency and bandwidth for linear vs interleave using matplotlib."
    )
    parser.add_argument(
        "--stats-dir",
        default="experiments/mapping_compare/stats",
        help="Directory containing ls_*_linear.stats and ls_*_interleave.stats files.",
    )
    parser.add_argument(
        "--workloads",
        default=None,
        help="Optional comma-separated workload stems to include, e.g. mixed4_rw80,page_migration_4k_batched.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output PDF path. Defaults to performance_<workload or first workload>.pdf",
    )
    parser.add_argument(
        "--single-panel",
        action="store_true",
        help="Render a single combined panel. Best used with one workload.",
    )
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


def extract_metric(stats_path):
    text = pathlib.Path(stats_path).read_text()

    cycles = extract_stat(text, "memory_system_cycles")

    read_hits = extract_stat(text, "read_row_hits_0") + extract_stat(text, "read_row_hits_1")
    read_misses = extract_stat(text, "read_row_misses_0") + extract_stat(text, "read_row_misses_1")
    read_conflicts = extract_stat(text, "read_row_conflicts_0") + extract_stat(text, "read_row_conflicts_1")
    write_hits = extract_stat(text, "write_row_hits_0") + extract_stat(text, "write_row_hits_1")
    write_misses = extract_stat(text, "write_row_misses_0") + extract_stat(text, "write_row_misses_1")
    write_conflicts = extract_stat(text, "write_row_conflicts_0") + extract_stat(text, "write_row_conflicts_1")

    done_reads = read_hits + read_misses + read_conflicts
    done_writes = write_hits + write_misses + write_conflicts

    read_latency = extract_stat(text, "read_latency_0") + extract_stat(text, "read_latency_1")
    avg_read_latency = read_latency / done_reads

    total_bytes = (done_reads + done_writes) * REQUEST_BYTES
    total_seconds = cycles * DDR5_3200_TCK_NS * 1e-9
    bandwidth_gbps = total_bytes / total_seconds / 1e9

    return avg_read_latency, bandwidth_gbps


def collect_pairs(stats_dir):
    stats_dir = pathlib.Path(stats_dir)
    linear_files = sorted(list(stats_dir.glob("ls_*_linear.stats")) + list(stats_dir.glob("simpleo3_*_linear.stats")))
    pairs = []
    for linear_path in linear_files:
        name = linear_path.name
        if name.startswith("ls_"):
            stem = name.removeprefix("ls_").removesuffix("_linear.stats")
        else:
            stem = name.removesuffix("_linear.stats")
        interleave_path = stats_dir / f"ls_{stem}_interleave.stats"
        if not interleave_path.exists():
            interleave_path = stats_dir / f"{stem}_interleave.stats"
        if interleave_path.exists():
            pairs.append((stem, linear_path, interleave_path))
    if not pairs:
        raise ValueError(f"No linear/interleave stat pairs found in {stats_dir}")
    return pairs


def filter_pairs(pairs, workloads_arg):
    if not workloads_arg:
        return pairs
    wanted = {item.strip() for item in workloads_arg.split(",") if item.strip()}
    filtered = [pair for pair in pairs if pair[0] in wanted]
    if not filtered:
        raise ValueError(f"No matching workloads found for: {sorted(wanted)}")
    return filtered


def humanize_workload(stem):
    labels = {
        "mixed4_rw80": "Mixed4 RW80",
        "random_mixed4_rw80": "Random Mixed4 RW80",
        "hybrid50_mixed4_rw80": "Hybrid50 Mixed4 RW80",
        "simpleo3_mixed4_rw80": "SimpleO3 Mixed4 RW80",
        "simpleo3_random_mixed4_rw80": "SimpleO3 Random Mixed4 RW80",
        "simpleo3_hybrid50_mixed4_rw80": "SimpleO3 Hybrid50 Mixed4 RW80",
        "simpleo3_page_migration_4k_batched": "SimpleO3 Page Migration 4KB Batched",
        "page_migration_4k": "Page Migration 4KB",
        "page_migration_4k_batched": "Page Migration 4KB Batched",
    }
    return labels.get(stem, stem)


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


def render_single_panel(workload, latency_pair, bandwidth_pair, output, no_value_labels):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    categories = ["Latency", "Bandwidth"]
    x = np.arange(len(categories))
    width = 0.28
    linear_color = "#46627e"
    interleave_color = "#c66f49"

    linear_vals = [latency_pair[0], bandwidth_pair[0]]
    interleave_vals = [latency_pair[1], bandwidth_pair[1]]

    bars_linear = ax.bar(x - width / 2, linear_vals, width, color=linear_color, label="Linear")
    bars_interleave = ax.bar(x + width / 2, interleave_vals, width, color=interleave_color, label="Interleave")

    ax.set_xticks(x, categories)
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

    if not no_value_labels:
        add_value_labels(ax, bars_linear)
        add_value_labels(ax, bars_interleave)

    fig.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


def render_multi_panel(workloads, latency_linear, latency_interleave, bandwidth_linear, bandwidth_interleave, output, no_value_labels):
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    fig, axes = plt.subplots(2, 1, figsize=(7.2, 5.8), sharex=True)
    fig.patch.set_facecolor("white")
    x = np.arange(len(workloads))
    width = 0.32
    linear_color = "#46627e"
    interleave_color = "#c66f49"

    panels = [
        (axes[0], "Normalized Latency", latency_linear, latency_interleave),
        (axes[1], "Normalized Bandwidth", bandwidth_linear, bandwidth_interleave),
    ]

    for ax, ylabel, linear_vals, interleave_vals in panels:
        ax.set_facecolor("white")
        bars_linear = ax.bar(x - width / 2, linear_vals, width, color=linear_color, label="Linear")
        bars_interleave = ax.bar(x + width / 2, interleave_vals, width, color=interleave_color, label="Interleave")
        ax.set_ylabel(ylabel)
        ax.axhline(1.0, color="#888888", linewidth=1.0, linestyle="--")
        ax.set_ylim(0, 1.5)
        ax.set_yticks([0.0, 0.5, 1.0, 1.5])
        style_axis_box(ax)
        if not no_value_labels:
            add_value_labels(ax, bars_linear)
            add_value_labels(ax, bars_interleave)

    axes[0].legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#bbbbbb", fontsize=9)
    axes[1].set_xticks(x, workloads)

    fig.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


def main():
    args = parse_args()
    pairs = filter_pairs(collect_pairs(args.stats_dir), args.workloads)

    workloads = []
    latency_linear = []
    latency_interleave = []
    bandwidth_linear = []
    bandwidth_interleave = []

    for stem, linear_path, interleave_path in pairs:
        linear_latency, linear_bw = extract_metric(linear_path)
        interleave_latency, interleave_bw = extract_metric(interleave_path)

        workloads.append(humanize_workload(stem))
        latency_linear.append(1.0)
        latency_interleave.append(interleave_latency / linear_latency)
        bandwidth_linear.append(1.0)
        bandwidth_interleave.append(interleave_bw / linear_bw)

    if args.output:
        output = pathlib.Path(args.output)
    else:
        if len(pairs) == 1:
            stem = pairs[0][0]
        else:
            stem = "linear_vs_interleave"
        output = pathlib.Path(f"performance_{stem}.pdf")

    if args.single_panel:
        if len(workloads) != 1:
            raise ValueError("--single-panel expects exactly one workload after filtering.")
        render_single_panel(
            workloads[0],
            [latency_linear[0], latency_interleave[0]],
            [bandwidth_linear[0], bandwidth_interleave[0]],
            output,
            args.no_value_labels,
        )
    else:
        render_multi_panel(
            workloads,
            latency_linear,
            latency_interleave,
            bandwidth_linear,
            bandwidth_interleave,
            output,
            args.no_value_labels,
        )

    print(output)


if __name__ == "__main__":
    main()
