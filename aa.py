from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

# Dark-to-light character ramp. The ramp is tuned for common monospace fonts.
RAMP = " .'\u0060^:,;Il!i><~+_-?][}{1)(|\\\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert an image into detailed text / ANSI / HTML art."
    )
    parser.add_argument("-i", "--image", required=True, help="Input image (JPEG/JFIF, PNG, WEBP, BMP, ...)")
    parser.add_argument("--width", type=int, default=160, help="Output character width (default: 160)")
    parser.add_argument("--mode", choices=("brightness", "edge", "hybrid"), default="hybrid",
                        help="Brightness mapping, edge emphasis, or a blend (default: hybrid)")
    parser.add_argument("--format", choices=("txt", "html", "ansi", "all"), default="all",
                        help="Output format (default: all)")
    parser.add_argument("-o", "--output", default=None,
                        help="Output file path/base name (default: input name + '_aa')")
    parser.add_argument("--contrast", type=float, default=1.25,
                        help="Contrast multiplier (default: 1.25)")
    parser.add_argument("--sharpness", type=float, default=2.0,
                        help="Image sharpening strength; 0 disables it (default: 2.0)")
    parser.add_argument("--edge-strength", type=float, default=0.30,
                        help="Edge contribution for hybrid mode, 0.0-1.0 (default: 0.30)")
    parser.add_argument("--background", choices=("black", "white"), default="black",
                        help="HTML/ANSI background (default: black)")
    return parser.parse_args()


def load_image(path: str) -> Image.Image:
    image_path = Path(path).expanduser()
    if not image_path.is_file():
        raise FileNotFoundError(f"Image not found: {image_path}")
    with Image.open(image_path) as source:
        source.load()
        return ImageOps.exif_transpose(source).convert("RGB")


def prepare_image(image: Image.Image, width: int, contrast: float,
                  sharpness: float) -> tuple[Image.Image, Image.Image]:
    # Sharpen the source before resizing to preserve fine details.
    if sharpness > 0:
        image = image.filter(ImageFilter.UnsharpMask(radius=1.5, percent=130, threshold=2))
        image = ImageEnhance.Sharpness(image).enhance(sharpness)
    # Terminal cells are roughly twice as tall as they are wide.
    height = max(1, round(image.height / image.width * width * 0.50))
    resized = image.resize((width, height), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(resized)
    gray = ImageOps.autocontrast(gray, cutoff=0.5)
    if contrast > 0:
        gray = ImageEnhance.Contrast(gray).enhance(contrast)
    gray = gray.filter(ImageFilter.UnsharpMask(radius=1.0, percent=90, threshold=2))
    return resized, gray

def make_art(image: Image.Image, width: int, mode: str, contrast: float,
             sharpness: float, edge_strength: float) -> tuple[list[str], list[list[tuple[int, int, int]]]]:
    resized, gray = prepare_image(image, width, contrast, sharpness)
    edge_image = ImageOps.grayscale(resized).filter(ImageFilter.FIND_EDGES)
    edge_image = ImageEnhance.Contrast(edge_image).enhance(2.0)

    pixels = gray.load()
    edge_pixels = edge_image.load()
    rgb_pixels = resized.load()
    lines: list[str] = []
    colors: list[list[tuple[int, int, int]]] = []

    for y in range(resized.height):
        chars: list[str] = []
        color_row: list[tuple[int, int, int]] = []
        for x in range(resized.width):
            brightness = pixels[x, y] / 255.0
            edge = edge_pixels[x, y] / 255.0
            if mode == "edge":
                value = max(0.0, min(1.0, brightness * 0.72 + (1.0 - edge) * 0.28))
            elif mode == "hybrid":
                value = max(0.0, min(1.0, brightness * (1.0 - edge_strength) + (1.0 - edge) * edge_strength))
            else:
                value = brightness
            index = round((1.0 - value) * (len(RAMP) - 1))
            chars.append(RAMP[index])
            color_row.append(rgb_pixels[x, y])
        lines.append("".join(chars).rstrip())
        colors.append(color_row)
    return lines, colors


def write_txt(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_html(path: Path, lines: list[str], colors: list[list[tuple[int, int, int]]],
               background: str) -> None:
    # Store one canvas in the DOM instead of creating a span for every character.
    bg = "#000" if background == "black" else "#fff"
    packed_colors = bytearray()
    for line, row in zip(lines, colors):
        for _, (r, g, b) in zip(line, row):
            packed_colors.extend((r, g, b))

    text_data = json.dumps(lines, ensure_ascii=True, separators=(",", ":"))
    color_data = base64.b64encode(packed_colors).decode("ascii")
    html_text = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Image ASCII Art</title>
<style>
html,body{{background:{bg};margin:0;padding:12px}}
#art{{display:block;max-width:100%;height:auto;image-rendering:auto}}
</style>
</head>
<body>
<canvas id="art"></canvas>
<script>
"use strict";
const lines = {text_data};
const encodedColors = "{color_data}";
const raw = atob(encodedColors);
const colors = new Uint8Array(raw.length);
for (let i = 0; i < raw.length; i++) colors[i] = raw.charCodeAt(i);

const canvas = document.getElementById("art");
const ctx = canvas.getContext("2d", {{ alpha: false }});
const cellWidth = 8;
const lineHeight = 12;
const fontSize = 10;
const columns = Math.max(0, ...lines.map(line => [...line].length));
canvas.width = columns * cellWidth;
canvas.height = lines.length * lineHeight;
ctx.fillStyle = "{bg}";
ctx.fillRect(0, 0, canvas.width, canvas.height);
ctx.font = fontSize + "px Consolas, 'Cascadia Mono', monospace";
ctx.textBaseline = "top";

let colorIndex = 0;
let rowIndex = 0;
function drawBatch() {{
    const stop = Math.min(rowIndex + 20, lines.length);
    for (; rowIndex < stop; rowIndex++) {{
        const chars = [...lines[rowIndex]];
        for (let col = 0; col < chars.length; col++) {{
            const r = colors[colorIndex++];
            const g = colors[colorIndex++];
            const b = colors[colorIndex++];
            ctx.fillStyle = "rgb(" + r + "," + g + "," + b + ")";
            ctx.fillText(chars[col], col * cellWidth, rowIndex * lineHeight);
        }}
    }}
    if (rowIndex < lines.length) requestAnimationFrame(drawBatch);
}}
drawBatch();
</script>
</body>
</html>
"""
    path.write_text(html_text, encoding="utf-8")

def write_ansi(path: Path, lines: list[str], colors: list[list[tuple[int, int, int]]],
               background: str) -> None:
    bg_code = "40" if background == "black" else "47"
    fg_default = "37" if background == "black" else "30"
    output: list[str] = []
    for line, row in zip(lines, colors):
        for char, (r, g, b) in zip(line, row):
            output.append(f"\x1b[38;2;{r};{g};{b}m{char}")
        output.append("\x1b[0m\n")
    path.write_text("".join(output), encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.width < 10 or args.width > 1000:
        raise SystemExit("--width must be between 10 and 1000")
    if args.sharpness < 0:
        raise SystemExit("--sharpness must be 0 or greater")
    if not 0.0 <= args.edge_strength <= 1.0:
        raise SystemExit("--edge-strength must be between 0.0 and 1.0")

    image = load_image(args.image)
    lines, colors = make_art(image, args.width, args.mode, args.contrast, args.sharpness, args.edge_strength)

    base = Path(args.output).expanduser() if args.output else Path(args.image).with_suffix("")
    if base.suffix.lower() in (".txt", ".html", ".ans", ".ansi"):
        base = base.with_suffix("")
    base.parent.mkdir(parents=True, exist_ok=True)

    formats = ("txt", "html", "ansi") if args.format == "all" else (args.format,)
    for fmt in formats:
        target = base.with_name(base.name + "_aa").with_suffix(
            {"txt": ".txt", "html": ".html", "ansi": ".ans"}[fmt]
        )
        if fmt == "txt":
            write_txt(target, lines)
        elif fmt == "html":
            write_html(target, lines, colors, args.background)
        else:
            write_ansi(target, lines, colors, args.background)
        print(f"Created: {target}")

    print(f"Done: {image.width}x{image.height} source -> {len(lines[0]) if lines else 0}x{len(lines)} characters")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Error: {exc}")
