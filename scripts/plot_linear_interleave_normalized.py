#!/usr/bin/env python3

import argparse
import pathlib
import re


DDR5_3200_TCK_NS = 0.625
REQUEST_BYTES = 64


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot normalized latency and bandwidth for linear vs interleave mappings as a PDF."
    )
    parser.add_argument(
        "--stats-dir",
        default="experiments/mapping_compare/stats",
        help="Directory containing ls_*_linear.stats and ls_*_interleave.stats files.",
    )
    parser.add_argument(
        "--output",
        default="experiments/mapping_compare/plots/linear_vs_interleave_normalized.pdf",
        help="Output PDF path.",
    )
    parser.add_argument(
        "--workloads",
        default=None,
        help="Optional comma-separated workload stems to include, e.g. mixed4_rw80,stream64.",
    )
    parser.add_argument(
        "--single-panel",
        action="store_true",
        help="Render a single combined panel. Best used with one workload.",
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
    linear_files = sorted(stats_dir.glob("ls_*_linear.stats"))
    pairs = []
    for linear_path in linear_files:
        stem = linear_path.name.removeprefix("ls_").removesuffix("_linear.stats")
        interleave_path = stats_dir / f"ls_{stem}_interleave.stats"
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
        "stream64": "Stream64",
        "mixed4_rw80": "Mixed4 RW80",
        "mixed7_rw80": "Mixed7 RW80",
        "page_migration_4k_batched": "Page Migration 4KB Batched",
    }
    return labels.get(stem, stem)


def pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def rgb_cmd(rgb):
    return f"{rgb[0] / 255:.4f} {rgb[1] / 255:.4f} {rgb[2] / 255:.4f}"


class PdfCanvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.commands = []

    def fill_rect(self, x, y, w, h, rgb):
        self.commands.append(f"{rgb_cmd(rgb)} rg\n{x:.2f} {y:.2f} {w:.2f} {h:.2f} re f\n")

    def stroke_rect(self, x, y, w, h, rgb, line_width=1.0):
        self.commands.append(
            f"{line_width:.2f} w\n{rgb_cmd(rgb)} RG\n{x:.2f} {y:.2f} {w:.2f} {h:.2f} re S\n"
        )

    def draw_line(self, x1, y1, x2, y2, rgb, line_width=1.0, dash=False):
        dash_cmd = "[4 4] 0 d\n" if dash else "[] 0 d\n"
        self.commands.append(
            f"{line_width:.2f} w\n{dash_cmd}{rgb_cmd(rgb)} RG\n{x1:.2f} {y1:.2f} m\n{x2:.2f} {y2:.2f} l\nS\n"
        )

    def draw_text(self, x, y, text, size=12, font="F1", rgb=(20, 20, 20)):
        escaped = pdf_escape(text)
        self.commands.append(
            "BT\n"
            f"/{font} {size} Tf\n"
            f"{rgb_cmd(rgb)} rg\n"
            f"1 0 0 1 {x:.2f} {y:.2f} Tm\n"
            f"({escaped}) Tj\n"
            "ET\n"
        )

    def save(self, path):
        content = "".join(self.commands).encode("ascii", errors="ignore")

        objects = []
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
        objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.width:.2f} {self.height:.2f}] "
                f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>"
            ).encode("ascii")
        )
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
        objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
        objects.append(
            f"<< /Length {len(content)} >>\nstream\n".encode("ascii") + content + b"endstream"
        )

        pdf = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(pdf))
            pdf.extend(f"{idx} 0 obj\n".encode("ascii"))
            pdf.extend(obj)
            pdf.extend(b"\nendobj\n")

        xref_offset = len(pdf)
        pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        pdf.extend(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        pdf.extend(
            (
                f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
                f"startxref\n{xref_offset}\n%%EOF\n"
            ).encode("ascii")
        )

        pathlib.Path(path).write_bytes(pdf)


def text_x_centered(x_center, text, size):
    return x_center - (len(text) * size * 0.26)


def draw_bar_panel(canvas, x0, y0, panel_w, panel_h, title, workloads, linear_vals, interleave_vals):
    left_pad = 58
    right_pad = 16
    top_pad = 32
    bottom_pad = 34
    plot_x0 = x0 + left_pad
    plot_y0 = y0 + bottom_pad
    plot_w = panel_w - left_pad - right_pad
    plot_h = panel_h - top_pad - bottom_pad

    max_val = max(max(linear_vals), max(interleave_vals), 1.0)
    max_val *= 1.18

    canvas.draw_text(text_x_centered(x0 + panel_w / 2, title, 13), y0 + panel_h - 18, title, size=13, font="F2")
    canvas.draw_line(plot_x0, plot_y0, plot_x0, plot_y0 + plot_h, (80, 80, 80))
    canvas.draw_line(plot_x0, plot_y0, plot_x0 + plot_w, plot_y0, (80, 80, 80))

    baseline_y = plot_y0 + plot_h * (1.0 / max_val)
    canvas.draw_line(plot_x0, baseline_y, plot_x0 + plot_w, baseline_y, (110, 110, 110), dash=True)

    for tick in [0.0, 0.5, 1.0, 1.5, 2.0]:
        if tick > max_val:
            continue
        y = plot_y0 + plot_h * (tick / max_val)
        canvas.draw_line(plot_x0 - 4, y, plot_x0, y, (80, 80, 80))
        canvas.draw_text(x0 + 8, y - 3, f"{tick:.1f}", size=9)

    group_w = plot_w / len(workloads)
    bar_w = group_w * 0.22
    linear_rgb = (107, 143, 113)
    interleave_rgb = (209, 122, 34)

    for idx, workload in enumerate(workloads):
        center_x = plot_x0 + group_w * (idx + 0.5)
        for delta, value, label, rgb in [
            (-bar_w * 0.65, linear_vals[idx], "Linear", linear_rgb),
            (bar_w * 0.65, interleave_vals[idx], "Interleave", interleave_rgb),
        ]:
            bar_x = center_x + delta - bar_w / 2
            bar_h = plot_h * (value / max_val)
            canvas.fill_rect(bar_x, plot_y0, bar_w, bar_h, rgb)
            canvas.stroke_rect(bar_x, plot_y0, bar_w, bar_h, (255, 255, 255), line_width=0.8)
            value_text = f"{value:.2f}"
            canvas.draw_text(text_x_centered(bar_x + bar_w / 2, value_text, 8), plot_y0 + bar_h + 6, value_text, size=8)
        canvas.draw_text(text_x_centered(center_x, workload, 9), y0 + 10, workload, size=9)

    legend_y = y0 + panel_h - 18
    legend_x = x0 + panel_w - 155
    canvas.fill_rect(legend_x, legend_y - 4, 10, 10, linear_rgb)
    canvas.draw_text(legend_x + 14, legend_y - 1, "Linear", size=9)
    canvas.fill_rect(legend_x + 62, legend_y - 4, 10, 10, interleave_rgb)
    canvas.draw_text(legend_x + 76, legend_y - 1, "Interleave", size=9)


def draw_single_panel(canvas, x0, y0, panel_w, panel_h, title, workload, latency_vals, bandwidth_vals):
    left_pad = 72
    right_pad = 26
    top_pad = 28
    bottom_pad = 54
    plot_x0 = x0 + left_pad
    plot_y0 = y0 + bottom_pad
    plot_w = panel_w - left_pad - right_pad
    plot_h = panel_h - top_pad - bottom_pad

    max_val = max(latency_vals + bandwidth_vals + [1.0]) * 1.16
    linear_rgb = (70, 98, 126)
    interleave_rgb = (198, 111, 73)
    grid_rgb = (214, 214, 214)
    axis_rgb = (90, 90, 90)
    text_rgb = (28, 28, 28)

    canvas.draw_text(
        text_x_centered(x0 + panel_w / 2, workload, 11),
        y0 + panel_h - 16,
        workload,
        size=11,
        font="F2",
        rgb=(102, 102, 102),
    )

    canvas.stroke_rect(plot_x0, plot_y0, plot_w, plot_h, axis_rgb, line_width=1.0)

    baseline_y = plot_y0 + plot_h * (1.0 / max_val)
    canvas.draw_line(plot_x0, baseline_y, plot_x0 + plot_w, baseline_y, (125, 125, 125), dash=True)

    tick_step = 0.2
    tick = 0.0
    while tick <= max_val + 1e-9:
        y = plot_y0 + plot_h * (tick / max_val)
        canvas.draw_line(plot_x0, y, plot_x0 + plot_w, y, grid_rgb, line_width=0.6)
        canvas.draw_line(plot_x0 - 4, y, plot_x0, y, axis_rgb)
        canvas.draw_text(x0 + 8, y - 3, f"{tick:.1f}", size=9, rgb=(96, 96, 96))
        tick += tick_step

    canvas.draw_text(x0 + 6, y0 + panel_h / 2, "Normalized", size=10, font="F2", rgb=(96, 96, 96))

    metrics = [
        ("Latency ↓", latency_vals),
        ("Bandwidth ↑", bandwidth_vals),
    ]
    group_w = plot_w / len(metrics)
    bar_w = group_w * 0.19

    for idx, (metric_name, vals) in enumerate(metrics):
        center_x = plot_x0 + group_w * (idx + 0.5)
        for delta, value, rgb in [
            (-bar_w * 0.7, vals[0], linear_rgb),
            (bar_w * 0.7, vals[1], interleave_rgb),
        ]:
            bar_x = center_x + delta - bar_w / 2
            bar_h = plot_h * (value / max_val)
            canvas.fill_rect(bar_x, plot_y0, bar_w, bar_h, rgb)
            canvas.stroke_rect(bar_x, plot_y0, bar_w, bar_h, (255, 255, 255), line_width=0.9)
            value_text = f"{value:.2f}"
            canvas.draw_text(
                text_x_centered(bar_x + bar_w / 2, value_text, 9),
                plot_y0 + bar_h + 8,
                value_text,
                size=9,
                font="F2",
                rgb=text_rgb,
            )
        canvas.draw_text(text_x_centered(center_x, metric_name, 12), y0 + 18, metric_name, size=12, font="F2", rgb=text_rgb)

    legend_y = y0 + panel_h - 34
    legend_x = x0 + panel_w - 126
    canvas.fill_rect(legend_x - 8, legend_y - 10, 112, 24, (255, 255, 255))
    canvas.stroke_rect(legend_x - 8, legend_y - 10, 112, 24, (180, 180, 180), line_width=0.8)
    canvas.fill_rect(legend_x, legend_y - 4, 10, 10, linear_rgb)
    canvas.draw_text(legend_x + 14, legend_y - 1, "Linear", size=9, rgb=text_rgb)
    canvas.fill_rect(legend_x + 62, legend_y - 4, 10, 10, interleave_rgb)
    canvas.draw_text(legend_x + 76, legend_y - 1, "Interleave", size=9, rgb=text_rgb)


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

    if args.single_panel:
        if len(workloads) != 1:
            raise ValueError("--single-panel expects exactly one workload after filtering.")
        width = 560
        height = 370
        canvas = PdfCanvas(width, height)
        canvas.fill_rect(0, 0, width, height, (255, 255, 255))
        draw_single_panel(
            canvas,
            18,
            16,
            width - 36,
            height - 32,
            "Normalized Linear vs Interleave",
            workloads[0],
            [latency_linear[0], latency_interleave[0]],
            [bandwidth_linear[0], bandwidth_interleave[0]],
        )
        output_path = pathlib.Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(output_path)
        print(output_path)
        return

    width = 700
    height = 520
    margin = 24
    panel_gap = 26
    panel_h = (height - margin * 2 - panel_gap) / 2
    panel_w = width - margin * 2

    canvas = PdfCanvas(width, height)
    canvas.fill_rect(0, 0, width, height, (248, 248, 245))
    canvas.draw_text(text_x_centered(width / 2, "Normalized Linear vs Interleave", 18), height - 24, "Normalized Linear vs Interleave", size=18, font="F2")
    canvas.draw_text(text_x_centered(width / 2, "Linear is normalized to 1.0 in each workload", 10), height - 42, "Linear is normalized to 1.0 in each workload", size=10, rgb=(90, 90, 90))

    draw_bar_panel(
        canvas,
        margin,
        margin + panel_h + panel_gap - 6,
        panel_w,
        panel_h,
        "Normalized Read Latency",
        workloads,
        latency_linear,
        latency_interleave,
    )
    draw_bar_panel(
        canvas,
        margin,
        margin - 6,
        panel_w,
        panel_h,
        "Normalized Bandwidth",
        workloads,
        bandwidth_linear,
        bandwidth_interleave,
    )

    output_path = pathlib.Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path)
    print(output_path)


if __name__ == "__main__":
    main()
