# Usage Guide

## Basic Operations

### Search Commands

```bash
# Full-text search
cli-query-search "keyword"

# Show timeline by date
cli-query-timeline

# List all ITEM topics
cli-query-items

# Show errors
cli-query-errors

# Interactive SQL mode
cli-query
```

### Configuration

Edit `config.json` to customize:
- Database path
- Log file location
- Search settings
- Output format

## Advanced Queries

```sql
-- Find commands from specific date
SELECT * FROM commands 
WHERE created_at > '2026-03-07'
LIMIT 10;

-- Search with FTS5
SELECT * FROM commands_fts 
WHERE commands_fts MATCH 'database AND deployment'
LIMIT 20;
```

## Output Formats

```bash
# JSON output
cli-query --format=json

# CSV export
cli-query --format=csv > export.csv

# Markdown report
cli-query --format=markdown > report.md
```

