#!/usr/bin/env bash
set -euo pipefail

# Reproduce .github/workflows/ci.yml steps locally
# Usage: source venv/bin/activate && ./scripts/ci_local.sh

echo "Updating pip and installing test tools..."
python -m pip install --upgrade pip
pip install pytest ruff

echo "Installing package in editable mode and dev deps..."
pip install -e .
pip install httpx pytest pytest-cov ruff

echo "Running ruff lint..."
ruff check .

echo "Running pytest..."
# Set environment variables similar to CI
export PYTHONPATH=src
export DATABASE_HOST=localhost
export DATABASE_USER=test
export DATABASE_PASSWORD=test
pytest

echo "CI local run complete."
