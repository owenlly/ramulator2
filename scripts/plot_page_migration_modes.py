#!/usr/bin/env python3

import argparse
import pathlib
import re


DDR5_3200_TCK_NS = 0.625
REQUEST_BYTES = 64


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot latency and bandwidth for four page-migration modes as a PDF."
    )
    parser.add_argument(
        "--output",
        default="experiments/mapping_compare/plots/summary_pdf/page_migration_modes_comparison.pdf",
        help="Output PDF path.",
    )
    return parser.parse_args()


def extract_stat(text, name, cast=int):
    match = re.search(rf"\b{name}:\s*([^\n]+)", text)
    if not match:
        raise ValueError(f"Missing stat: {name}")
    return cast(match.group(1))


def extract_metrics(stats_path):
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

    def draw_line(self, x1, y1, x2, y2, rgb, line_width=1.0):
        self.commands.append(
            f"{line_width:.2f} w\n[] 0 d\n{rgb_cmd(rgb)} RG\n{x1:.2f} {y1:.2f} m\n{x2:.2f} {y2:.2f} l\nS\n"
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


def draw_panel(canvas, x0, y0, panel_w, panel_h, title, labels, values, max_val, colors):
    left_pad = 62
    right_pad = 16
    top_pad = 28
    bottom_pad = 52
    plot_x0 = x0 + left_pad
    plot_y0 = y0 + bottom_pad
    plot_w = panel_w - left_pad - right_pad
    plot_h = panel_h - top_pad - bottom_pad

    canvas.draw_text(text_x_centered(x0 + panel_w / 2, title, 13), y0 + panel_h - 18, title, size=13, font="F2")
    canvas.draw_line(plot_x0, plot_y0, plot_x0, plot_y0 + plot_h, (80, 80, 80))
    canvas.draw_line(plot_x0, plot_y0, plot_x0 + plot_w, plot_y0, (80, 80, 80))

    for frac in [0.0, 0.25, 0.5, 0.75, 1.0]:
        value = max_val * frac
        y = plot_y0 + plot_h * frac
        canvas.draw_line(plot_x0 - 4, y, plot_x0, y, (80, 80, 80))
        canvas.draw_text(x0 + 6, y - 3, f"{value:.1f}", size=9)

    bar_w = plot_w / (len(values) * 1.7)
    gap = bar_w * 0.7
    x = plot_x0 + gap
    for idx, value in enumerate(values):
        bar_h = plot_h * (value / max_val)
        canvas.fill_rect(x, plot_y0, bar_w, bar_h, colors[idx])
        canvas.stroke_rect(x, plot_y0, bar_w, bar_h, (255, 255, 255), line_width=0.8)
        value_text = f"{value:.2f}"
        canvas.draw_text(text_x_centered(x + bar_w / 2, value_text, 8), plot_y0 + bar_h + 6, value_text, size=8)
        canvas.draw_text(text_x_centered(x + bar_w / 2, labels[idx], 8), y0 + 10, labels[idx], size=8)
        x += bar_w + gap


def main():
    args = parse_args()

    stats_dir = pathlib.Path("experiments/mapping_compare/stats")
    series = [
        ("Interleaved\nLinear", stats_dir / "ls_page_migration_4k_linear.stats", (98, 127, 158)),
        ("Interleaved\nInterleave", stats_dir / "ls_page_migration_4k_interleave.stats", (214, 155, 84)),
        ("Batched\nLinear", stats_dir / "ls_page_migration_4k_batched_linear.stats", (115, 156, 126)),
        ("Batched\nInterleave", stats_dir / "ls_page_migration_4k_batched_interleave.stats", (179, 108, 181)),
    ]

    labels = []
    latencies = []
    bandwidths = []
    colors = []
    for label, path, color in series:
        latency, bandwidth = extract_metrics(path)
        labels.append(label)
        latencies.append(latency)
        bandwidths.append(bandwidth)
        colors.append(color)

    width = 720
    height = 520
    margin = 24
    panel_gap = 26
    panel_h = (height - margin * 2 - panel_gap) / 2
    panel_w = width - margin * 2

    canvas = PdfCanvas(width, height)
    canvas.fill_rect(0, 0, width, height, (248, 248, 245))
    title = "Page Migration 4KB: Interleaved vs Batched"
    canvas.draw_text(text_x_centered(width / 2, title, 18), height - 24, title, size=18, font="F2")

    draw_panel(
        canvas,
        margin,
        margin + panel_h + panel_gap - 6,
        panel_w,
        panel_h,
        "Average Read Latency (cycles)",
        labels,
        latencies,
        max(latencies) * 1.18,
        colors,
    )
    draw_panel(
        canvas,
        margin,
        margin - 6,
        panel_w,
        panel_h,
        "Total Bandwidth (GB/s)",
        labels,
        bandwidths,
        max(bandwidths) * 1.18,
        colors,
    )

    output_path = pathlib.Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path)
    print(output_path)


if __name__ == "__main__":
    main()
