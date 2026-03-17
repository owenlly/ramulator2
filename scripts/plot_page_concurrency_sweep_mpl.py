#!/usr/bin/env python3

import argparse
import pathlib
import re

import matplotlib.pyplot as plt


DDR5_3200_TCK_NS = 0.625
REQUEST_BYTES = 64


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot page-concurrency sweep for linear vs interleave."
    )
    parser.add_argument(
        "--stats-dir",
        required=True,
        help="Directory containing page_concurrency_*_{linear,interleave}.stats files.",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output PDF path.",
    )
    parser.add_argument(
        "--prefix",
        default="page_concurrency",
        help="Stats filename prefix, e.g. page_concurrency or page_serial_concurrency.",
    )
    parser.add_argument(
        "--xlabel",
        default="Concurrent Pages",
        help="X-axis label.",
    )
    return parser.parse_args()


def extract_stat(text, name, cast=int):
    match = re.search(rf"\b{name}:\s*([^\n]+)", text)
    if not match:
        raise ValueError(f"Missing stat: {name}")
    return cast(match.group(1))


def metric_from_stats(path):
    text = pathlib.Path(path).read_text()

    cycles = extract_stat(text, "memory_system_cycles")
    read_hits = extract_stat(text, "read_row_hits_0") + extract_stat(text, "read_row_hits_1")
    read_misses = extract_stat(text, "read_row_misses_0") + extract_stat(text, "read_row_misses_1")
    read_conflicts = extract_stat(text, "read_row_conflicts_0") + extract_stat(text, "read_row_conflicts_1")
    done_reads = read_hits + read_misses + read_conflicts
    read_latency = extract_stat(text, "read_latency_0") + extract_stat(text, "read_latency_1")

    avg_read_latency = read_latency / done_reads
    total_bytes = done_reads * REQUEST_BYTES
    total_seconds = cycles * DDR5_3200_TCK_NS * 1e-9
    bandwidth_gbps = total_bytes / total_seconds / 1e9

    return avg_read_latency, bandwidth_gbps


def main():
    args = parse_args()
    stats_dir = pathlib.Path(args.stats_dir)
    concurrencies = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]

    linear_latency = []
    interleave_latency = []
    linear_bandwidth = []
    interleave_bandwidth = []

    for count in concurrencies:
        linear_stats = stats_dir / f"{args.prefix}_{count}_linear.stats"
        interleave_stats = stats_dir / f"{args.prefix}_{count}_interleave.stats"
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

    fig, axes = plt.subplots(2, 1, figsize=(6.6, 5.4), sharex=True)
    fig.patch.set_facecolor("white")

    colors = {"linear": "#46627e", "interleave": "#c66f49"}
    markers = {"linear": "o", "interleave": "s"}

    x = list(range(len(concurrencies)))

    panels = [
        (axes[0], "Avg. Read Latency", linear_latency, interleave_latency),
        (axes[1], "Bandwidth (GB/s)", linear_bandwidth, interleave_bandwidth),
    ]

    for ax, ylabel, linear_vals, interleave_vals in panels:
        ax.set_facecolor("white")
        ax.plot(
            x,
            linear_vals,
            color=colors["linear"],
            marker=markers["linear"],
            linewidth=1.8,
            markersize=5,
            label="Linear",
        )
        ax.plot(
            x,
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
    axes[1].set_xlabel(args.xlabel)
    axes[1].set_xticks(x, [str(value) for value in concurrencies], rotation=0)

    fig.tight_layout()
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
