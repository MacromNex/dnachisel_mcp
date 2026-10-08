#!/bin/bash
# Quick setup script for DnaChisel MCP
# DNA sequence optimization tools powered by DnaChisel library

set -e
cd "$(dirname "$0")"

echo "Setting up DnaChisel MCP..."

# Create conda/mamba environment with Python 3.12 (reuse ./env if present)
if [ ! -x ./env/bin/python ]; then
  (command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.12 pip -y) || \
  (command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.12 pip -y) || \
  (echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)
else
  echo "Environment ./env already exists - reusing it"
fi

# Fetch the DNA Chisel library (repo/ is gitignored)
if [ ! -d repo/DnaChisel ]; then
  git clone https://github.com/Edinburgh-Genome-Foundry/DnaChisel.git repo/DnaChisel
fi

# Install DnaChisel with the reports extras.
# Do NOT use [reports,tests]: the 'tests' extra pulls genome_collector, whose
# ez_setup sdist does not build on Python 3.12.
./env/bin/pip install -e "repo/DnaChisel[reports]"
./env/bin/pip install pytest pytest-cov geneblocks primer3-py

# Install MCP dependencies
./env/bin/pip install --force-reinstall --no-cache-dir fastmcp loguru click pandas

echo "Setup complete for DnaChisel MCP!"
echo "To activate: source ./env/bin/activate (venv) or conda activate ./env"
