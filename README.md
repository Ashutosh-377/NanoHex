# NanoHex v2.0.1

<p align="center">
  <img src="nanohex-logo.png" alt="NanoHex Logo">
</p>
<h1 align="center">NanoHex</h1>
<p align="center">A lightweight, palette-based image format.</p>

NanoHex is a small palette-based raster image format. It stores a canvas size, a hexadecimal RGB palette, and pixel rows encoded with run-length encoding (RLE).

## Features

- Configurable output dimensions (nearest-neighbour resizing).
- Adaptive palette quantisation with 1–16 colours.
- One hexadecimal digit per palette index.
- Row-wise RLE to represent repeated pixels compactly.
- Decoder validation for malformed sections, dimensions, colours, runs, and palette references.
- PNG (and other Pillow-supported image formats) input/output.
- Transparent input pixels are composited onto white; NHX v2 stores RGB colours only.

## Requirements

- Python 3.10+
- Pillow 9.1+

Install NanoHex from PyPI:

```bash
python -m pip install nanohex
```

Alternatively, install from a source checkout:

```bash
python -m pip install .
```

## Usage

Encode an image into a 32×32 NHX file using up to 16 colours:

```bash
python -m pip install .
python -m nanohex encode input.png output.nhx
```

Choose dimensions and palette size:

```bash
python -m nanohex encode input.png output.nhx --width 64 --height 64 --colors 12
```

Decode an NHX file:

```bash
python -m nanohex decode output.nhx decoded.png
```

Enlarge the decoded image by an integer factor using nearest-neighbour scaling:

```bash
python -m nanohex decode output.nhx decoded.png --scale 10
```

## NHX file structure

An NHX file is UTF-8 text with three required sections, in any order:

```text
@size
h=8
w=8

@palette
#FFFFFF
#000000
#af0000

@data
0*8
0*5:2*3
1*3:2*5
...
```

### `@size`

Defines positive integer canvas dimensions with `w` (width) and `h` (height). The decoder currently limits each dimension to 10,000 and the total canvas to 25 million pixels.

### `@palette`

Contains 1–16 RGB colours in `#RRGGBB` notation. Palette entries are addressed by a single hexadecimal digit: `0`–`9`, `A`–`F`.

### `@data`

Contains exactly `h` non-empty rows. Each row must expand to exactly `w` pixels. Runs use `INDEX*COUNT`, separated by colons. For example, `A*4:0*2` means four pixels using palette entry `A`, followed by two pixels using entry `0`.

For compatibility with earlier NanoHex files, rows containing an uncompressed sequence of hexadecimal indices are also accepted (for example, `0110`).

## Compatibility and limitations

- v2.0.1 preserves the original `@size`, `@palette`, and `@data` layout and the original one-digit palette-index/RLE representation.
- Existing files using up to 16 palette entries and valid row data remain readable.
- Alpha/transparency is not represented in NHX; the encoder composites transparent pixels onto white.
- Animation, metadata, arbitrary colour profiles, and palettes larger than 16 colours are not supported.
- Encoding resizes to the requested dimensions before quantisation; decoding reconstructs the stored dimensions.

The full format definition is available in [docs/NHX_FORMAT.md](docs/NHX_FORMAT.md).

## Tests

Run the test suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](LICENSE).
