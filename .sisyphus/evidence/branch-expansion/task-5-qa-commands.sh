#!/bin/bash
# QA Gate Commands for videoauto project

set -e

echo "Running Lint..."
if python3 -c "import flake8" &> /dev/null; then
    python3 -m flake8 src/ tests/ --max-line-length=120
else
    echo "Warning: flake8 not installed, skipping lint."
fi

echo "Running Type Check..."
if python3 -c "import mypy" &> /dev/null; then
    python3 -m mypy src/ --ignore-missing-imports
else
    echo "Warning: mypy not installed, skipping type check."
fi

echo "Running Tests..."
python3 -m pytest tests/ -v

echo "Running Build Smoke Test..."
python3 build.py --project ./projects/demo --dry-run

echo "QA Gate Passed Successfully!"
