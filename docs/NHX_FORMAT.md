# NHX text format — version 2

This document specifies the text representation read and written by NanoHex 2.0.0.

## Encoding model

An NHX image consists of a rectangular raster, an ordered RGB palette, and one row of palette indices per raster row. Each palette index is a single hexadecimal digit, so the format supports at most 16 palette entries.

## Grammar

The file is UTF-8 text. The three section headers are mandatory and occur exactly once; section order is not significant. Blank lines are ignored.

```text
@size
h=<positive integer>
w=<positive integer>

@palette
#RRGGBB
...

@data
<row>
...
```

- `@size`: exactly one `h` and one `w` value.
- `@palette`: 1–16 six-digit RGB colours, each prefixed by `#`.
- `@data`: exactly `h` non-empty rows, each expanding to exactly `w` palette indices.

## Pixel rows

A row is a colon-separated sequence of runs. A run is:

```text
<hexadecimal palette index>*<positive decimal count>
```

Example: `0*5:A*2:1*1` expands to `00000AA1`.

For backward compatibility, a row may instead be a contiguous sequence of hexadecimal palette indices, such as `00AA1`. Mixed plain and run tokens are accepted as colon-separated tokens, provided each token is valid.

Indices are case-insensitive on input. Encoders emit uppercase hexadecimal indices and positive decimal run lengths.

## Decoder validation limits

NanoHex 2.0.0 rejects invalid/missing/duplicate sections, invalid RGB colours, invalid palette indices, non-positive or excessive run lengths, incorrect row widths/counts, and invalid dimensions. Width and height are each limited to 10,000; the total canvas is limited to 25,000,000 pixels.

## Colour and image semantics

The format stores RGB only. Alpha is not stored; the v2 encoder composites transparent source pixels onto opaque white before resizing and quantisation. Image resizing uses nearest-neighbour sampling. Decoding reconstructs the stored pixel dimensions; optional integer enlargement is a decoder presentation option and does not alter the NHX file.
