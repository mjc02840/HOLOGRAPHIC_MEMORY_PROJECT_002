# HOLOGRAPHIC_MEMORY_PROJECT_002

**Full-text searchable CLI and terminal output logging with SQLite3 FTS5**

## Overview

HOLOGRAPHIC_MEMORY_PROJECT captures and indexes all terminal/CLI output with sub-millisecond full-text search capabilities using SQLite3 FTS5. Perfect for developers, DevOps engineers, and researchers who need to track work history.

### Key Features

- ✅ **Automatic CLI Capture** - Captures all terminal input/output automatically
- ✅ **Full-Text Search** - Sub-millisecond FTS5 searches on 10M+ records
- ✅ **Zero Configuration** - Works out of the box with minimal setup
- ✅ **Bash Aliases** - Quick-access shortcuts for common queries
- ✅ **Python Interface** - Query builder and analysis tools
- ✅ **Multiple Output Formats** - JSON, CSV, markdown reports

## Quick Start

### Installation

```bash
bash setup.sh
```

### Basic Usage

```bash
# Capture CLI output
source knowledge-db-aliases.sh

# Search for work related to keyword
cli-query-search "database"

# View timeline of work
cli-query-timeline

# Interactive SQL mode
cli-query
```

## Project Structure

```
HOLOGRAPHIC_MEMORY_PROJECT_002/
├── src/
│   ├── search_cli.py          # Main search interface
│   ├── parser_level3.py       # Log parser
│   └── analyze_persistent.py  # Analysis tools
├── sql/
│   └── create-knowledge-db.sql # FTS5 schema
├── docs/
│   ├── INSTALLATION.md
│   ├── USAGE.md
│   ├── QUERIES.md
│   └── ARCHITECTURE.md
├── examples/
│   └── sample-queries.sh
├── setup.sh                    # Installation script
├── LICENSE                     # MIT License
└── README.md                   # This file
```

## Documentation

- **[Installation Guide](docs/INSTALLATION.md)** - Complete setup instructions
- **[Usage Guide](docs/USAGE.md)** - How to use the system
- **[Query Examples](docs/QUERIES.md)** - FTS5 search patterns
- **[Architecture](docs/ARCHITECTURE.md)** - System design and components

## Requirements

- Python 3.8+
- SQLite3 with FTS5 support
- Bash 4.0+
- Linux/macOS/WSL

## License

MIT License - See LICENSE file

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## Support

For issues, questions, or suggestions, open a GitHub issue.

---

**Created:** 2026-03-08
**Status:** Production Ready
**Maintained By:** M Jcar
