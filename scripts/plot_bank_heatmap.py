#!/usr/bin/env python3

import argparse
import math
import pathlib
import re


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot per-channel bank heatmaps from RequestDistribution stats as a PDF."
    )
    parser.add_argument("stats", help="Path to a Ramulator stats file.")
    parser.add_argument(
        "--bankgroups",
        type=int,
        required=True,
        help="Number of bankgroups per rank used when arranging the heatmap.",
    )
    parser.add_argument(
        "--banks",
        type=int,
        required=True,
        help="Number of banks per bankgroup used when arranging the heatmap.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output PDF path. Defaults to <stats stem>_bank_heatmap.pdf",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Optional output directory. The PDF filename will still be derived from the stats filename unless --output is set.",
    )
    parser.add_argument(
        "--title",
        type=str,
        default=None,
        help="Optional figure title.",
    )
    parser.add_argument(
        "--normalize",
        choices=["none", "per-channel", "global"],
        default="none",
        help="Normalize heatmap colors by raw counts, per-channel share, or global share.",
    )
    parser.add_argument(
        "--annotate",
        choices=["raw", "normalized", "percent", "none"],
        default="raw",
        help="Cell annotation mode: raw counts, normalized values, percentages, or no text.",
    )
    parser.add_argument(
        "--color-min",
        type=float,
        default=None,
        help="Optional fixed minimum for the color scale, in normalized units.",
    )
    parser.add_argument(
        "--color-max",
        type=float,
        default=None,
        help="Optional fixed maximum for the color scale, in normalized units.",
    )
    return parser.parse_args()


def extract_controller_blocks(stats_text):
    matches = list(re.finditer(r"(?m)^  Controller:\n", stats_text))
    blocks = []
    for idx, match in enumerate(matches):
        start = match.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(stats_text)
        blocks.append(stats_text[start:end])
    return blocks


def extract_channel_id(block):
    match = re.search(r"^\s+id:\s+Channel\s+(\d+)\s*$", block, flags=re.MULTILINE)
    if not match:
        raise ValueError("Failed to find controller channel id in stats block.")
    return int(match.group(1))


def extract_bank_counts(block):
    match = re.search(
        r"request_distribution_bank_counts:\n((?:\s*-\s+\d+\n)+)",
        block,
        flags=re.MULTILINE,
    )
    if not match:
        raise ValueError("Failed to find request_distribution_bank_counts in controller block.")
    return [int(num) for num in re.findall(r"-\s+(\d+)", match.group(1))]


def reshape_counts(counts, bankgroups, banks):
    expected_count = bankgroups * banks
    if len(counts) != expected_count:
        raise ValueError(
            f"Found {len(counts)} bank counts, expected {expected_count} "
            f"for bankgroups={bankgroups}, banks={banks}."
        )
    return [counts[i * banks:(i + 1) * banks] for i in range(bankgroups)]


def make_heatmap_arrays(stats_path, bankgroups, banks):
    text = pathlib.Path(stats_path).read_text()
    controller_blocks = extract_controller_blocks(text)
    if not controller_blocks:
        raise ValueError("No controller blocks found in stats file.")

    arrays = []
    for block in controller_blocks:
        channel_id = extract_channel_id(block)
        counts = extract_bank_counts(block)
        arrays.append((channel_id, reshape_counts(counts, bankgroups, banks)))
    return sorted(arrays, key=lambda item: item[0])


def normalize_arrays(arrays, mode):
    if mode == "none":
        return arrays

    normalized = []
    if mode == "per-channel":
        for channel_id, data in arrays:
            total = sum(value for row in data for value in row)
            scale = float(total) if total else 1.0
            normalized.append(
                (channel_id, [[value / scale for value in row] for row in data])
            )
        return normalized

    if mode == "global":
        grand_total = sum(value for _, data in arrays for row in data for value in row)
        scale = float(grand_total) if grand_total else 1.0
        for channel_id, data in arrays:
            normalized.append(
                (channel_id, [[value / scale for value in row] for row in data])
            )
        return normalized

    raise ValueError(f"Unsupported normalize mode: {mode}")


def lerp(a, b, t):
    return a + (b - a) * t


def color_for(value, vmin, vmax):
    if vmax <= vmin:
        t = 0.0
    else:
        t = max(0.0, min(1.0, (value - vmin) / (vmax - vmin)))

    # Approximate matplotlib's viridis colormap with a small set of anchors.
    anchors = [
        (0.0, (68, 1, 84)),
        (0.2, (59, 82, 139)),
        (0.4, (33, 145, 140)),
        (0.6, (94, 201, 98)),
        (0.8, (170, 220, 50)),
        (1.0, (253, 231, 37)),
    ]
    for idx in range(len(anchors) - 1):
        left_t, left_rgb = anchors[idx]
        right_t, right_rgb = anchors[idx + 1]
        if t <= right_t:
            local_t = 0.0 if right_t == left_t else (t - left_t) / (right_t - left_t)
            return tuple(int(lerp(left_rgb[i], right_rgb[i], local_t)) for i in range(3))
    return anchors[-1][1]


def text_color_for(rgb):
    r, g, b = rgb
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return (255, 255, 255) if luminance < 140 else (17, 17, 17)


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

    def draw_text(self, x, y, text, size=12, font="F1", rgb=(17, 17, 17)):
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
    # Rough width estimate for Helvetica-like fonts.
    return x_center - (len(text) * size * 0.24)


def format_annotation(raw_value, norm_value, mode):
    if mode == "none":
        return None
    if mode == "raw":
        return str(raw_value)
    if mode == "normalized":
        return f"{norm_value:.3f}"
    if mode == "percent":
        return f"{norm_value * 100:.1f}%"
    raise ValueError(f"Unsupported annotate mode: {mode}")


def render_pdf(raw_arrays, render_arrays, output_path, title, normalize_mode, annotate_mode, color_min, color_max):
    cell_w = 68
    cell_h = 42
    panel_gap = 40
    left_pad = 70
    subtitle_gap = 0
    top_pad = (70 + subtitle_gap) if title else (38 + subtitle_gap)
    bottom_pad = 34
    legend_w = 86
    right_pad = 56 + legend_w
    label_gap = 18

    bankgroups = len(render_arrays[0][1])
    banks = len(render_arrays[0][1][0])
    panel_w = banks * cell_w
    panel_h = bankgroups * cell_h
    width = left_pad + panel_w + right_pad
    height = top_pad + len(render_arrays) * panel_h + (len(render_arrays) - 1) * panel_gap + bottom_pad

    flat_values = [value for _, data in render_arrays for row in data for value in row]
    vmin = color_min if color_min is not None else min(flat_values)
    vmax = color_max if color_max is not None else max(flat_values)

    canvas = PdfCanvas(width, height)
    canvas.fill_rect(0, 0, width, height, (255, 255, 255))

    if title:
        canvas.draw_text(text_x_centered(width / 2, title, 18), height - 28, title, size=18, font="F2")
    for panel_idx, ((channel_id, raw_data), (_, data)) in enumerate(zip(raw_arrays, render_arrays)):
        top_y = height - top_pad - panel_idx * (panel_h + panel_gap)
        origin_x = left_pad
        origin_y = top_y - panel_h

        channel_label = f"Channel {channel_id}"
        canvas.draw_text(
            text_x_centered(origin_x + panel_w / 2, channel_label, 14),
            top_y + 16,
            channel_label,
            size=14,
            font="F2",
        )

        for bank in range(banks):
            label = f"B{bank}"
            x = origin_x + bank * cell_w + cell_w / 2
            canvas.draw_text(text_x_centered(x, label, 9), top_y + 2, label, size=9, font="F1", rgb=(68, 68, 68))

        for bg in range(bankgroups):
            label = f"BG{bg}"
            y = origin_y + panel_h - (bg + 0.5) * cell_h - 3
            canvas.draw_text(origin_x - label_gap - len(label) * 2, y, label, size=9, font="F1", rgb=(68, 68, 68))

        for bg, row in enumerate(data):
            for bank, value in enumerate(row):
                x = origin_x + bank * cell_w
                y = origin_y + panel_h - (bg + 1) * cell_h
                fill = color_for(value, vmin, vmax)
                canvas.fill_rect(x, y, cell_w, cell_h, fill)
                canvas.stroke_rect(x, y, cell_w, cell_h, (255, 255, 255), line_width=1.0)
                value_text = format_annotation(raw_data[bg][bank], value, annotate_mode)
                if value_text is not None:
                    canvas.draw_text(
                        text_x_centered(x + cell_w / 2, value_text, 9),
                        y + cell_h / 2 - 4,
                        value_text,
                        size=9,
                        font="F1",
                        rgb=text_color_for(fill),
                    )

    # Shared continuous legend at the right for direct cross-figure comparison.
    legend_x = left_pad + panel_w + 16
    legend_w = 18
    legend_h = 150
    legend_steps = 120
    tick_count = 6
    legend_top = (height - legend_h) / 2
    for step in range(legend_steps):
        frac_lo = step / legend_steps
        value = vmin + (vmax - vmin) * frac_lo
        y = legend_top + legend_h * frac_lo
        h = legend_h / legend_steps
        fill = color_for(value, vmin, vmax)
        canvas.fill_rect(legend_x, y, legend_w, h + 0.4, fill)
    canvas.stroke_rect(legend_x, legend_top, legend_w, legend_h, (205, 205, 205), line_width=0.8)

    for tick_idx in range(tick_count):
        frac = tick_idx / (tick_count - 1) if tick_count > 1 else 0.0
        value = vmin + (vmax - vmin) * frac
        y = legend_top + legend_h * frac
        canvas.commands.append(
            f"0.60 w\n{rgb_cmd((150, 150, 150))} RG\n"
            f"{legend_x + legend_w:.2f} {y:.2f} m {legend_x + legend_w + 5:.2f} {y:.2f} l S\n"
        )
        if annotate_mode == "percent":
            label = f"{value * 100:.0f}%"
        elif annotate_mode == "normalized":
            label = f"{value:.2f}"
        else:
            label = f"{value:.0f}"
        canvas.draw_text(legend_x + legend_w + 10, y - 3, label, size=9, rgb=(70, 70, 70))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path)


def main():
    args = parse_args()
    stats_path = pathlib.Path(args.stats)
    if args.output:
        output_path = pathlib.Path(args.output)
    else:
        filename = f"{stats_path.stem}_bank_heatmap.pdf"
        output_path = pathlib.Path(args.output_dir) / filename if args.output_dir else stats_path.with_name(filename)
    raw_arrays = make_heatmap_arrays(stats_path, args.bankgroups, args.banks)
    render_arrays = normalize_arrays(raw_arrays, args.normalize)
    render_pdf(
        raw_arrays,
        render_arrays,
        output_path,
        args.title,
        args.normalize,
        args.annotate,
        args.color_min,
        args.color_max,
    )
    print(output_path)


if __name__ == "__main__":
    main()
