# Installation Guide

## Requirements

- Python 3.8 or higher
- SQLite3 with FTS5 support
- Bash 4.0 or higher
- Linux, macOS, or WSL

## Step 1: Clone Repository

```bash
git clone https://github.com/mjc02840/HOLOGRAPHIC_MEMORY_PROJECT_002.git
cd HOLOGRAPHIC_MEMORY_PROJECT_002
```

## Step 2: Run Setup

```bash
bash setup.sh
```

This will:
- Create necessary directories
- Install Python dependencies
- Initialize SQLite database
- Set up bash aliases

## Step 3: Verify Installation

```bash
cli-query --help
```

Should display help information.

## Step 4: Start Capturing

```bash
source knowledge-db-aliases.sh
# Now all terminal commands are captured
```

## Troubleshooting

**SQLite3 FTS5 not available:**
```bash
sqlite3 --version  # Check version (3.9.0+)
```

**Python import errors:**
```bash
pip install -r requirements.txt
```

**Permission denied:**
```bash
chmod +x setup.sh src/*.py
```

