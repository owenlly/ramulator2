#!/usr/bin/env python3

import argparse
import pathlib
import re

import matplotlib.pyplot as plt


DDR5_3200_TCK_NS = 0.625
REQUEST_BYTES = 64


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot page-migration batch sweep for linear vs interleave."
    )
    parser.add_argument(
        "--stats-dir",
        default="experiments/mapping_compare/stats/page_migration",
        help="Directory containing ls_page_migration_4k*.stats files.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output PDF path.",
    )
    return parser.parse_args()


def load_stats(path):
    pattern = re.compile(r"^([^\s:]+):\s+([-+0-9.eE]+)$")
    values = {}
    for line in pathlib.Path(path).read_text().splitlines():
        match = pattern.match(line.strip())
        if match:
            values[match.group(1)] = float(match.group(2))
    return values


def metric_from_stats(path):
    values = load_stats(path)

    read_hits = sum(values.get(f"read_row_hits_{idx}", 0) for idx in (0, 1))
    read_misses = sum(values.get(f"read_row_misses_{idx}", 0) for idx in (0, 1))
    read_conflicts = sum(values.get(f"read_row_conflicts_{idx}", 0) for idx in (0, 1))
    write_hits = sum(values.get(f"write_row_hits_{idx}", 0) for idx in (0, 1))
    write_misses = sum(values.get(f"write_row_misses_{idx}", 0) for idx in (0, 1))
    write_conflicts = sum(values.get(f"write_row_conflicts_{idx}", 0) for idx in (0, 1))

    done_reads = read_hits + read_misses + read_conflicts
    done_writes = write_hits + write_misses + write_conflicts
    read_latency = values.get("read_latency_0", 0) + values.get("read_latency_1", 0)
    avg_read_latency = read_latency / done_reads

    total_bytes = (done_reads + done_writes) * REQUEST_BYTES
    total_seconds = values["memory_system_cycles"] * DDR5_3200_TCK_NS * 1e-9
    bandwidth_gbps = total_bytes / total_seconds / 1e9

    return avg_read_latency, bandwidth_gbps


def stats_prefix(batch_size):
    return f"ls_page_migration_4k_batch{batch_size}"


def main():
    args = parse_args()
    stats_dir = pathlib.Path(args.stats_dir)
    batches = [1, 2, 4, 8, 16, 32, 64]
    positions = list(range(len(batches)))

    linear_latency = []
    interleave_latency = []
    linear_bandwidth = []
    interleave_bandwidth = []

    for batch in batches:
        prefix = stats_prefix(batch)
        linear_stats = stats_dir / f"{prefix}_linear.stats"
        interleave_stats = stats_dir / f"{prefix}_interleave.stats"
        ll, lb = metric_from_stats(linear_stats)
        il, ib = metric_from_stats(interleave_stats)
        linear_latency.append(ll)
        interleave_latency.append(il)
        linear_bandwidth.append(lb)
        interleave_bandwidth.append(ib)

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    fig, axes = plt.subplots(2, 1, figsize=(6.4, 5.2), sharex=True)
    fig.patch.set_facecolor("white")

    colors = {"linear": "#46627e", "interleave": "#c66f49"}
    markers = {"linear": "o", "interleave": "s"}

    panels = [
        (axes[0], "Avg. Read Latency", linear_latency, interleave_latency),
        (axes[1], "Bandwidth (GB/s)", linear_bandwidth, interleave_bandwidth),
    ]

    for ax, ylabel, linear_vals, interleave_vals in panels:
        ax.set_facecolor("white")
        ax.plot(
            positions,
            linear_vals,
            color=colors["linear"],
            marker=markers["linear"],
            linewidth=1.8,
            markersize=5,
            label="Linear",
        )
        ax.plot(
            positions,
            interleave_vals,
            color=colors["interleave"],
            marker=markers["interleave"],
            linewidth=1.8,
            markersize=5,
            label="Interleave",
        )
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", color="#d9d9d9", linewidth=0.8)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(1.0)
            spine.set_color("#555555")
        ax.tick_params(axis="both", labelsize=10, colors="#333333")

    axes[0].legend(
        loc="upper center",
        ncol=2,
        frameon=True,
        facecolor="white",
        edgecolor="#bbbbbb",
        fontsize=9,
    )
    axes[1].set_xlabel("Batch Size")
    axes[1].set_xticks(positions, [str(batch) for batch in batches])

    fig.tight_layout()
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
