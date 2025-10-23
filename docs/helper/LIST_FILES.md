# File Navigation and Search Commands

This document provides useful commands for navigating and searching through the codebase.

## Basic File Listing

### List files in directory structure
```bash
# Show directory structure with tree
tree -L 2  # Limit to 2 levels of depth

# Exclude common directories to reduce noise
tree -L 2 -I "node_modules|.git|.venv|__pycache__|.pytest_cache"
```

## Finding Files by Name

### Find files with specific name pattern (case insensitive)
```bash
# Find all Python files
find . -type f -name "*.py" | sort

# Find files containing specific text in filename (case insensitive)
find . -type f -iname "*proactive*" | sort

# Exclude irrelevant directories
find . -type f -iname "*handler*" -not -path "*/\.*" -not -path "*/venv/*" -not -path "*/__pycache__/*"
```

## Searching File Contents

### Search for text within files
```bash
# Search for text in all Python files
grep -r "some_text" --include="*.py" .

# Case insensitive search
grep -r -i "proactive" --include="*.py" --include="*.json" .

# List only filenames of matches
grep -l -r -i "search_term" --include="*.py" .

# Exclude unwanted directories
grep -r "search_term" --include="*.py" . | grep -v "\.git\|\.venv\|__pycache__"
```

## Visualizing Directory Structure with Tree

### Display files matching a pattern in tree format
```bash
# Show all Python files in a tree structure
find . -name "*.py" -not -path "*/\.*" | sort | xargs -I {} dirname {} | uniq | xargs tree -P "*.py" --prune

# Show files with specific name pattern
find . -type f -iname "*proactive*" -not -path "*/\.*" | sort | xargs -I {} dirname {} | uniq | xargs tree -P "*proactive*" --prune
```

## Common Directories to Exclude

When searching through the project, consider excluding these directories to reduce noise:
- `.git` - Git repository data
- `.venv` - Python virtual environment
- `__pycache__` - Python compiled bytecode
- `.pytest_cache` - Pytest cache
- `node_modules` - Node.js dependencies
- `.build` - Build artifacts

## Tips

- Use `-not -path "*/pattern/*"` with find to exclude directories
- Use `--include="*.ext"` with grep to filter by file extension
- Use `-i` flag for case-insensitive searches
- Pipe results through `sort` for organized output
- Use `grep -v "pattern"` to exclude lines containing a pattern
