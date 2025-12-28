# Fluid Format Shifter ⚡️

A heavy-optimized, high-accuracy format conversion tool designed for record speed.

## Features
- **Fastest Parsers**: Uses `orjson` (JSON), `polars` (CSV/Parquet), and `msgpack` for maximum throughput.
- **Smart Conversion**: Automatically flattens nested structures when converting to tabular formats (CSV, Excel).
- **Auto-Detect**: Sniffs file content to identify formats even without extensions.
- **Stream Support**: Works with standard pipes (stdin/stdout).
- **Lazy Loading**: Zero overhead for unused formats.

## Supported Formats
- **Data**: JSON, YAML, TOML, XML, Msgpack, INI
- **Tabular**: CSV, Parquet, Excel (XLSX)

## Usage
Basic conversion:
```bash
./fluid-shift data.json result.yaml
```

Using pipes:
```bash
cat data.json | ./fluid-shift - - --from json --to csv > result.csv
```

Verbose mode for debugging:
```bash
./fluid-shift data.json result.parquet -v
```

## Performance Note
This tool prioritizes performance by using Rust-backed libraries (`polars`, `orjson`) and avoiding heavy imports until the specific format handler is requested.
