# Changelog

## [2.0.1] - 2026-12-05

### Fixed
- Fixed image encoding on Pillow versions that do not provide `Image.get_flattened_data()`.
- Read indexed pixel data through `Image.tobytes()`, which is compatible with the supported Pillow API.
- Updated automated tests to avoid the same unsupported image-data method.
- Removed generated build artifacts from the release source archive.


## [2.0.0] - 2026-11-16

### Added
- Installable Python project metadata and `nanohex` command entry point.
- Dedicated NHX v2 format specification.
- Unified command-line interface for image encoding and decoding.
- Configurable dimensions, palette size, and decode scaling.
- Strict NHX structure and pixel-data validation.
- White-background compositing for transparent source images.
- Automated tests for round trips, sample-file decoding, scaling, malformed input, and legacy uncompressed rows.
- Formal format specification and compatibility notes in the README.

### Fixed
- Corrected palette extraction so only palette entries actually referenced by image pixels are written.
- Removed the invalid `len(max_color)` palette-trimming operation.
- Replaced fragile section indexing and unchecked run expansion with validated parsing.
- Avoided crashes on empty data, invalid hexadecimal indices, missing sections, and inconsistent row dimensions.
- Decoder now saves an output image rather than relying on an interactive image viewer.

### Compatibility
- Retains the original `@size`, `@palette`, and `@data` sections.
- Retains single-hex-digit palette indices and colon-separated `INDEX*COUNT` runs.
- Continues to accept legacy uncompressed hexadecimal pixel rows.
