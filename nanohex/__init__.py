"""NanoHex v2: palette-based image encoding with row-wise run-length encoding."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Iterable

from PIL import Image

_HEX_INDEX = re.compile(r"^[0-9A-Fa-f]$")
_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


class NanoHexError(ValueError):
    """Raised when an NHX file or image cannot be processed."""


def _run_length_encode(row: Iterable[int]) -> str:
    values = list(row)
    if not values:
        raise NanoHexError("Cannot encode an empty image row")
    runs: list[str] = []
    current = values[0]
    count = 1
    for value in values[1:]:
        if value == current:
            count += 1
        else:
            runs.append(f"{current:X}*{count}")
            current, count = value, 1
    runs.append(f"{current:X}*{count}")
    return ":".join(runs)


def encode_image(input_path: str | Path, output_path: str | Path,
                 width: int = 32, height: int = 32, max_colors: int = 16) -> Path:
    """Convert an image to NHX. Alpha is composited onto white before encoding."""
    if width < 1 or height < 1:
        raise NanoHexError("Width and height must be positive integers")
    if not 1 <= max_colors <= 16:
        raise NanoHexError("max_colors must be between 1 and 16 (NHX uses one hex digit per index)")

    source = Path(input_path)
    destination = Path(output_path)
    try:
        with Image.open(source) as opened:
            rgba = opened.convert("RGBA")
            background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            flattened = Image.alpha_composite(background, rgba).convert("RGB")
            resized = flattened.resize((width, height), Image.Resampling.NEAREST)
            quantized = resized.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
            indices = list(quantized.tobytes())
            raw_palette = quantized.getpalette()
    except (OSError, ValueError) as exc:
        raise NanoHexError(f"Could not read or process image '{source}': {exc}") from exc

    used_indices = sorted(set(indices))
    if not used_indices:
        raise NanoHexError("The input image contains no pixels")
    palette: list[str] = []
    remap: dict[int, int] = {}
    for new_index, old_index in enumerate(used_indices):
        offset = old_index * 3
        rgb = raw_palette[offset:offset + 3]
        if len(rgb) != 3:
            raise NanoHexError("Image palette is incomplete")
        palette.append("#{:02X}{:02X}{:02X}".format(*rgb))
        remap[old_index] = new_index

    rows: list[str] = []
    for y in range(height):
        row_indices = [remap[value] for value in indices[y * width:(y + 1) * width]]
        rows.append(_run_length_encode(row_indices))

    destination.parent.mkdir(parents=True, exist_ok=True)
    content = ["@size", f"h={height}", f"w={width}", "", "@palette", *palette, "", "@data", *rows]
    destination.write_text("\n".join(content) + "\n", encoding="utf-8", newline="\n")
    return destination


def _parse_sections(text: str) -> tuple[int, int, list[str], list[str]]:
    lines = text.splitlines()
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line_number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if line.startswith("@"):
            if line not in ("@size", "@palette", "@data"):
                raise NanoHexError(f"Line {line_number}: unknown section '{line}'")
            if line in sections:
                raise NanoHexError(f"Line {line_number}: duplicate section '{line}'")
            current = line
            sections[current] = []
        elif current is not None:
            if line:
                sections[current].append(line)
        elif line:
            raise NanoHexError(f"Line {line_number}: content found before first section")

    missing = [name for name in ("@size", "@palette", "@data") if name not in sections]
    if missing:
        raise NanoHexError("Missing required section(s): " + ", ".join(missing))

    dimensions: dict[str, int] = {}
    for entry in sections["@size"]:
        if "=" not in entry:
            raise NanoHexError(f"Invalid size entry '{entry}'; expected key=value")
        key, value = (part.strip() for part in entry.split("=", 1))
        if key not in ("w", "h") or key in dimensions:
            raise NanoHexError(f"Invalid or duplicate size key '{key}'")
        try:
            dimensions[key] = int(value)
        except ValueError as exc:
            raise NanoHexError(f"Invalid integer for size '{key}': {value}") from exc
    if set(dimensions) != {"w", "h"}:
        raise NanoHexError("@size must define both w and h")
    width, height = dimensions["w"], dimensions["h"]
    if not (1 <= width <= 10000 and 1 <= height <= 10000):
        raise NanoHexError("Canvas dimensions must be between 1 and 10000")
    if width * height > 25_000_000:
        raise NanoHexError("Canvas exceeds the 25-million-pixel safety limit")

    palette = [entry.upper() for entry in sections["@palette"]]
    if not 1 <= len(palette) <= 16:
        raise NanoHexError("Palette must contain between 1 and 16 colours")
    for color in palette:
        if not _HEX_COLOR.fullmatch(color):
            raise NanoHexError(f"Invalid palette colour '{color}'; expected #RRGGBB")

    rows: list[str] = []
    for row_number, line in enumerate(sections["@data"], start=1):
        decoded = ""
        for token in line.split(":"):
            token = token.strip()
            if not token:
                raise NanoHexError(f"Data row {row_number}: empty run between separators")
            if "*" in token:
                if token.count("*") != 1:
                    raise NanoHexError(f"Data row {row_number}: malformed run '{token}'")
                index, count_text = (part.strip() for part in token.split("*", 1))
                if not _HEX_INDEX.fullmatch(index):
                    raise NanoHexError(f"Data row {row_number}: invalid palette index '{index}'")
                try:
                    count = int(count_text)
                except ValueError as exc:
                    raise NanoHexError(f"Data row {row_number}: invalid run length '{count_text}'") from exc
                if count < 1 or count > width:
                    raise NanoHexError(f"Data row {row_number}: run length must be between 1 and {width}")
                decoded += index.upper() * count
            else:
                if not token or any(not _HEX_INDEX.fullmatch(char) for char in token):
                    raise NanoHexError(f"Data row {row_number}: invalid pixel sequence '{token}'")
                decoded += token.upper()
            if len(decoded) > width:
                raise NanoHexError(f"Data row {row_number}: expands beyond declared width {width}")
        if len(decoded) != width:
            raise NanoHexError(f"Data row {row_number}: expected {width} pixels, got {len(decoded)}")
        for char in decoded:
            if int(char, 16) >= len(palette):
                raise NanoHexError(f"Data row {row_number}: palette index {char} is out of range")
        rows.append(decoded)

    if len(rows) != height:
        raise NanoHexError(f"Expected {height} data rows, got {len(rows)}")
    return width, height, palette, rows


def decode_image(input_path: str | Path, output_path: str | Path,
                 scale: int = 1) -> Path:
    """Decode an NHX file and save an RGB image."""
    if scale < 1:
        raise NanoHexError("Scale must be a positive integer")
    source, destination = Path(input_path), Path(output_path)
    try:
        text = source.read_text(encoding="utf-8")
    except OSError as exc:
        raise NanoHexError(f"Could not read NHX file '{source}': {exc}") from exc
    width, height, palette, rows = _parse_sections(text)
    rgb_palette = [tuple(bytes.fromhex(color[1:])) for color in palette]
    pixels = [rgb_palette[int(index, 16)] for row in rows for index in row]
    image = Image.new("RGB", (width, height))
    image.putdata(pixels)
    if scale != 1:
        image = image.resize((width * scale, height * scale), Image.Resampling.NEAREST)
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        image.save(destination)
    except OSError as exc:
        raise NanoHexError(f"Could not save decoded image '{destination}': {exc}") from exc
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(prog="nanohex", description="Encode and decode NanoHex (.nhx) images")
    commands = parser.add_subparsers(dest="command", required=True)
    enc = commands.add_parser("encode", help="Convert an image to NHX")
    enc.add_argument("input", help="Input image path")
    enc.add_argument("output", help="Output .nhx path")
    enc.add_argument("--width", type=int, default=32)
    enc.add_argument("--height", type=int, default=32)
    enc.add_argument("--colors", type=int, default=16, help="Maximum palette colours (1-16)")
    dec = commands.add_parser("decode", help="Convert NHX to an image")
    dec.add_argument("input", help="Input .nhx path")
    dec.add_argument("output", help="Output image path, e.g. decoded.png")
    dec.add_argument("--scale", type=int, default=1, help="Nearest-neighbour integer enlargement")
    args = parser.parse_args()
    try:
        if args.command == "encode":
            result = encode_image(args.input, args.output, args.width, args.height, args.colors)
        else:
            result = decode_image(args.input, args.output, args.scale)
    except NanoHexError as exc:
        parser.exit(2, f"nanohex: error: {exc}\n")
    print(f"Created {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
