#!/bin/bash
# Quick setup script for DnaChisel MCP
# DNA sequence optimization tools powered by DnaChisel library

set -e
cd "$(dirname "$0")"

echo "Setting up DnaChisel MCP..."

# Create conda/mamba environment with Python 3.12
(command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.12 pip -y) || \
(command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.12 pip -y) || \
(echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)

# Install DnaChisel with reports and tests
./env/bin/pip install -e repo/DnaChisel[reports,tests]

# Install MCP dependencies
./env/bin/pip install --force-reinstall --no-cache-dir fastmcp loguru click pandas

echo "Setup complete for DnaChisel MCP!"
echo "To activate: source ./env/bin/activate (venv) or conda activate ./env"
