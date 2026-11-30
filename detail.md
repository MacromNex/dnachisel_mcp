# DnaChisel MCP

> A Model Context Protocol (MCP) server providing DNA sequence optimization tools powered by the DNA Chisel library. Enables DNA sequence optimization, codon harmonization, restriction site management, GC content optimization, and manufacturing constraints.

## Table of Contents
- [Overview](#overview)
- [Installation](#installation)
- [Local Usage (Scripts)](#local-usage-scripts)
- [MCP Server Installation](#mcp-server-installation)
- [Using with Claude Code](#using-with-claude-code)
- [Using with Gemini CLI](#using-with-gemini-cli)
- [Available Tools](#available-tools)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)

## Overview

DnaChisel MCP provides comprehensive DNA sequence optimization through both standalone scripts and MCP server integration. This enables optimization of DNA sequences for improved expression, synthesis compatibility, and manufacturing constraints.

### Features
- DNA sequence optimization for synthesis providers (Gen9, IDT, Twist, GenScript)
- Codon optimization for multiple organisms (E. coli, S. cerevisiae, H. sapiens, etc.)
- GC content targeting with sliding window analysis
- Restriction enzyme site removal and avoidance
- Manufacturing constraint compliance (homopolymers, GC limits, forbidden sequences)
- Both synchronous (immediate) and asynchronous (background) processing
- Comprehensive batch processing capabilities
- Complete job management system for long-running tasks

### Directory Structure
```
./
├── README.md               # This file
├── env/                    # Conda environment (Python 3.12)
├── src/
│   ├── server.py           # MCP server
│   ├── utils.py            # Server utilities
│   ├── jobs/               # Job management system
│   │   ├── __init__.py
│   │   └── manager.py      # Async job manager
│   └── tools/              # Tool modules
│       └── __init__.py
├── scripts/
│   ├── restriction_site_removal.py      # Remove restriction sites
│   ├── gc_content_optimization.py       # Optimize GC content
│   ├── codon_optimization.py            # Codon optimization
│   ├── manufacturing_constraints.py     # Synthesis provider constraints
│   ├── comprehensive_optimization.py    # Multi-objective optimization
│   ├── cleanup_jobs.py                  # Safe jobs/ cleanup (dry-run default)
│   └── lib/                # Shared utilities
│       ├── __init__.py
│       ├── io.py           # File I/O functions
│       ├── utils.py        # General utilities
│       └── analysis.py     # Analysis functions
├── examples/
│   └── data/               # Demo data
│       ├── sample_gene.fasta           # Sample coding sequence with restriction sites
│       ├── high_gc_sequence.fasta      # High GC content sequence for testing
│       ├── example_sequence.gbk        # GenBank example with annotations
│       ├── record.gb                   # Multi-objective optimization example
│       └── README.md                   # Data description
├── tests/                  # test_mcp.py, run_integration_tests.py, test_cleanup_jobs.py
├── configs/                # Configuration files
│   ├── restriction_site_removal_config.json
│   ├── gc_content_optimization_config.json
│   ├── codon_optimization_config.json
│   ├── manufacturing_constraints_config.json
│   ├── comprehensive_optimization_config.json
│   └── default_config.json
└── repo/                   # Original DnaChisel repository
```

---

## Installation

### Prerequisites
- Conda or Mamba (mamba recommended for faster installation)
- Python 3.10+
- Linux/macOS environment

### Quick Setup

The easiest way to set up the environment is using the provided setup script:

```bash
cd dnachisel_mcp
bash quick_setup.sh
```

This will automatically:
- Create a conda/mamba environment (or venv as fallback), reusing `./env` if it already exists
- Clone DnaChisel into `repo/` if it is missing
- Install DnaChisel with all optional dependencies (`[reports,tests]`) and the MCP/test dependencies

### Manual Installation (Alternative)

If you prefer manual installation:

```bash
# Create conda environment
mamba create -p ./env python=3.12 pip -y
mamba activate ./env

# Fetch the DNA Chisel library (repo/ is gitignored - it is not in this repo)
git clone https://github.com/Edinburgh-Genome-Foundry/DnaChisel.git repo/DnaChisel

# Install DNA Chisel with all optional dependencies.
# The 'tests' extra pulls genome_collector, whose ancient ez_setup needs
# pkg_resources (removed in setuptools 81+), so pin setuptools and build it
# without pip's build isolation before installing the extras.
pip install "setuptools<81"
pip install --no-build-isolation genome_collector==0.1.6
pip install -e "repo/DnaChisel[reports,tests]"

# Install MCP dependencies
pip install --force-reinstall --no-cache-dir fastmcp loguru click pandas
```

---

## Local Usage (Scripts)

You can use the scripts directly without MCP for local processing.

### Available Scripts

| Script | Description | Example |
|--------|-------------|---------|
| `scripts/restriction_site_removal.py` | Remove restriction enzyme sites from DNA sequences | See below |
| `scripts/gc_content_optimization.py` | Optimize GC content for manufacturing constraints | See below |
| `scripts/codon_optimization.py` | Optimize codon usage for specific organisms | See below |
| `scripts/manufacturing_constraints.py` | Apply DNA synthesis provider constraints | See below |
| `scripts/comprehensive_optimization.py` | Complete multi-objective optimization workflow | See below |

### Script Examples

#### Restriction Site Removal

```bash
# Activate environment
mamba activate ./env

# Run script with sample data
python scripts/restriction_site_removal.py \
  --input examples/data/sample_gene.fasta \
  --output results/restriction_optimized.fasta \
  --enzyme BsaI --enzyme BsmBI
```

**Parameters:**
- `--input, -i`: Input FASTA file or DNA sequence string (required)
- `--output, -o`: Output FASTA file path (optional; when omitted nothing is written - the result is only printed)
- `--enzyme, -e`: Specific enzymes to avoid (optional; default: the built-in set
  of 10 enzymes in `DEFAULT_CONFIG` - Type IIS cutters plus common restriction
  enzymes, including the 7 bp cutters AarI and SapI)

#### GC Content Optimization

```bash
python scripts/gc_content_optimization.py \
  --input examples/data/high_gc_sequence.fasta \
  --output results/gc_optimized.fasta \
  --gc-min 0.4 --gc-max 0.6
```

**Parameters:**
- `--input, -i`: Input FASTA file or DNA sequence string (required)
- `--output, -o`: Output FASTA file path (optional; when omitted nothing is written - the result is only printed)
- `--gc-min`: Minimum GC content (0.0-1.0, default: 0.4)
- `--gc-max`: Maximum GC content (0.0-1.0, default: 0.6)
- `--window-size`: Window size for local GC analysis (default: 50)

#### Codon Optimization

```bash
python scripts/codon_optimization.py \
  --input examples/data/sample_gene.fasta \
  --output results/codon_optimized.fasta \
  --species e_coli
```

**Parameters:**
- `--input, -i`: Input coding DNA sequence file or string (required)
- `--output, -o`: Output FASTA file path (optional; when omitted nothing is written - the result is only printed)
- `--species, -s`: Target organism (e_coli, s_cerevisiae, h_sapiens, etc.)

#### Manufacturing Constraints

```bash
python scripts/manufacturing_constraints.py \
  --input examples/data/sample_gene.fasta \
  --output results/manufacturing_compliant.fasta \
  --provider gen9
```

**Parameters:**
- `--input, -i`: Input DNA sequence file or string (required)
- `--output, -o`: Output FASTA file path (optional; when omitted nothing is written - the result is only printed)
- `--provider, -p`: Synthesis provider (gen9, idtdna, twist, genscript)

#### Comprehensive Optimization

```bash
python scripts/comprehensive_optimization.py \
  --input examples/data/sample_gene.fasta \
  --output results/fully_optimized.fasta \
  --species e_coli \
  --gc-target 0.5
```

**Parameters:**
- `--input, -i`: Input coding DNA sequence file or string (required)
- `--output, -o`: Output FASTA file path (optional; when omitted nothing is written - the result is only printed)
- `--species, -s`: Target organism for codon optimization
- `--gc-target`: Target GC content (0.0-1.0, default: 0.5)
- `--coding-start` / `--coding-end` / `--coding-strand`: Coding region(s) to
  codon-optimize and hold the translation of (repeat the flags for several
  regions; a single `--coding-strand` applies to all of them).

> Scope note: the GC target and the manufacturing constraints (restriction
> sites, homopolymers, GC windows) apply to the **whole sequence**, so bases
> outside the given coding regions can also change. Only the translation of the
> specified regions is preserved.

---

## MCP Server Installation

### Option 1: Using fastmcp (Recommended)

```bash
# FastMCP 4.x: install into a client (claude-code, claude-desktop, cursor, goose)
fastmcp install claude-code src/server.py --name DnaChisel \
  --with loguru --with-editable repo/DnaChisel

# ...or just print a reusable MCP config JSON
fastmcp install mcp-json src/server.py --name DnaChisel \
  --with loguru --with-editable repo/DnaChisel
```

> FastMCP 4 renamed this command: `fastmcp install <server.py>` (FastMCP < 4)
> is now `fastmcp install <client> <server.py>`.
>
> If `DnaChisel` is already registered the install exits 1 with
> `... exists in local config`; remove it first (e.g.
> `claude mcp remove DnaChisel`).

### Option 2: Manual Installation for Claude Code

```bash
# Add MCP server to Claude Code
claude mcp add DnaChisel -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Verify installation
claude mcp list
```

> Re-running `claude mcp add DnaChisel ...` when it is already registered exits
> 1 with `MCP server DnaChisel already exists in local config`; run
> `claude mcp remove DnaChisel` first (see Troubleshooting).

### Option 3: Configure manually in `~/.claude.json`

Claude Code reads MCP servers from `~/.claude.json` (user scope) - an
`mcpServers` block in `~/.claude/settings.json` is **not** read. Add
(replace `/absolute/path/to` with where you cloned this repo):

```json
{
  "mcpServers": {
    "DnaChisel": {
      "command": "/absolute/path/to/dnachisel_mcp/env/bin/python",
      "args": ["/absolute/path/to/dnachisel_mcp/src/server.py"]
    }
  }
}
```

---

## Using with Claude Code

After installing the MCP server, you can use it directly in Claude Code.

### Quick Start

```bash
# Start Claude Code
claude
```

### Example Prompts

#### Tool Discovery
```
What tools are available from DnaChisel?
```

#### Basic Usage
```
Use remove_restriction_sites with input file @examples/data/sample_gene.fasta
```

#### With Specific Parameters
```
Use optimize_gc_content on @examples/data/high_gc_sequence.fasta with gc_min 0.4 and gc_max 0.6
```

#### Long-Running Tasks (Submit API)
```
Submit codon optimization for @examples/data/sample_gene.fasta targeting e_coli species
Then check the job status
```

#### Batch Processing
```
Process these files in batch with restriction site removal:
- @examples/data/sample_gene.fasta
- @examples/data/high_gc_sequence.fasta
```

### Using @ References

In Claude Code, use `@` to reference files and directories:

| Reference | Description |
|-----------|-------------|
| `@examples/data/sample_gene.fasta` | Reference a specific file |
| `@configs/codon_optimization_config.json` | Reference a config file |
| `@results/` | Reference output directory |

---

## Using with Gemini CLI

### Configuration

Add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "DnaChisel": {
      "command": "/absolute/path/to/dnachisel_mcp/env/bin/python",
      "args": ["/absolute/path/to/dnachisel_mcp/src/server.py"]
    }
  }
}
```

### Example Prompts

```bash
# Start Gemini CLI
gemini

# Example prompts (same as Claude Code)
> What tools are available?
> Use remove_restriction_sites with file examples/data/sample_gene.fasta
```

---

## Available Tools

### Quick Operations (Sync API)

These tools return results immediately (they call the script in-process):

| Tool | Description | Parameters |
|------|-------------|------------|
| `remove_restriction_sites` | Remove restriction enzyme sites from DNA sequences | `input_file`, `enzyme_names`, `output_file` |
| `optimize_gc_content` | Optimize GC content for manufacturing constraints | `input_file`, `gc_min`, `gc_max`, `window_size`, `output_file` |
| `apply_manufacturing_constraints` | Apply synthesis provider constraints | `input_file`, `provider`, `output_file` |

### Long-Running Tasks (Submit API)

These tools run in the background and return a job_id for tracking
(runtime scales with the input; the bundled demo sequences finish in seconds):

| Tool | Description | Parameters |
|------|-------------|------------|
| `submit_codon_optimization` | Submit codon optimization for background processing | `input_file`, `species`, `output_dir`, `job_name` |
| `submit_comprehensive_optimization` | Submit comprehensive DNA optimization | `input_file`, `species`, `gc_target`, `output_dir`, `job_name` |

### Batch Processing Tools

| Tool | Description |
|------|-------------|
| `submit_batch_restriction_site_removal` | Process multiple files for restriction site removal |
| `submit_batch_gc_optimization` | Process multiple files for GC content optimization |

### Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get results when completed |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

### Utility Tools

| Tool | Description |
|------|-------------|
| `validate_dna_sequence` | Validate DNA sequence compatibility |
| `get_optimization_presets` | Get available species, providers, enzyme sets |

---

## Examples

### Example 1: Quick Restriction Site Removal

**Goal:** Remove restriction enzyme sites from a sample gene for cloning compatibility

**Using Script:**
```bash
python scripts/restriction_site_removal.py \
  --input examples/data/sample_gene.fasta \
  --output results/example1/restriction_optimized.fasta
```

**Using MCP (in Claude Code):**
```
Use remove_restriction_sites to process @examples/data/sample_gene.fasta and save results to results/example1/restriction_optimized.fasta
```

**Expected Output:**
- Optimized DNA sequence without targeted restriction enzyme sites
- Statistics showing nucleotide changes and enzymes removed

### Example 2: GC Content Optimization

**Goal:** Optimize extreme GC content sequence to meet synthesis requirements

**Using Script:**
```bash
python scripts/gc_content_optimization.py \
  --input examples/data/high_gc_sequence.fasta \
  --gc-min 0.4 --gc-max 0.6 \
  --output results/example2/gc_optimized.fasta
```

**Using MCP (in Claude Code):**
```
Run optimize_gc_content on @examples/data/high_gc_sequence.fasta with gc_min 0.4 and gc_max 0.6
```

**Expected Output:**
- GC-optimized sequence within target range (40-60%)
- Before/after GC content analysis
- Sliding window GC content statistics

### Example 3: Codon Optimization for E. coli

**Goal:** Optimize codon usage for improved expression in E. coli while maintaining protein sequence

**Using Script:**
```bash
python scripts/codon_optimization.py \
  --input examples/data/sample_gene.fasta \
  --species e_coli \
  --output results/example3/codon_optimized.fasta
```

**Using MCP (in Claude Code):**
```
Submit codon optimization for @examples/data/sample_gene.fasta targeting e_coli
```

**Expected Output:**
- Codon-optimized DNA sequence for E. coli expression
- Protein sequence verification (unchanged)
- Statistics on codon changes and CAI score improvement

### Example 4: Batch Processing

**Goal:** Process multiple files at once with the same optimization

**Using Script:**
```bash
for f in examples/data/*.fasta; do
  python scripts/restriction_site_removal.py --input "$f" --output "results/batch/$(basename "$f")"
done
```

**Using MCP (in Claude Code):**
```
Submit batch restriction site removal for all FASTA files in @examples/data/
```

**Expected Output:**
- Multiple optimized files in batch output directory
- Consolidated job tracking for the entire batch
- Individual statistics for each processed file

---

## Demo Data

The `examples/data/` directory contains sample data for testing:

| File | Description | Use With |
|------|-------------|----------|
| `sample_gene.fasta` | Sample coding sequence with restriction sites, homopolymers, and suboptimal codons (~720 bp) | All optimization tools |
| `high_gc_sequence.fasta` | High GC content sequence for testing GC optimization (~400 bp, ~100% GC) | GC content optimization |
| `example_sequence.gbk` | GenBank example with annotations from DnaChisel repository | GenBank format testing |
| `record.gb` | Multi-objective optimization example from DnaChisel repository | Comprehensive optimization |

---

## Configuration Files

The `configs/` directory contains configuration templates:

| Config | Description | Parameters |
|--------|-------------|------------|
| `restriction_site_removal_config.json` | Enzyme sets and optimization settings | `default_enzymes`, `max_enzymes`, `enzyme_sets`, `optimization` |
| `gc_content_optimization_config.json` | GC content targets and window settings | `gc_min`, `gc_max`, `window_size`, `window_gc_min`, `window_gc_max`, `presets` |
| `codon_optimization_config.json` | Species info and optimization settings | `species`, `available_species`, `default_protein_length`, `verify_translation`, `species_info` |
| `manufacturing_constraints_config.json` | Provider-specific constraints | `default_provider`, `available_providers`, `default_sequence_length`, `providers` |
| `comprehensive_optimization_config.json` | Multi-objective optimization settings | `species`, `gc_target`, `manufacturing_provider`, `optimization_phases`, `optimization_weights`, `presets` |
| `default_config.json` | Global defaults/metadata template (**not read by the scripts**) | `global_settings`, `output_settings`, `paths`, `sequence_defaults`, ... |

> Only the keys the scripts actually read take effect. The richer blocks
> (`enzyme_sets`, `presets`, `providers`, `species_info`, `optimization*`,
> `validation`, and all of `default_config.json`) are not wired into the
> scripts yet - see `configs/README.md`.

### Config Example

This is the shape `scripts/gc_content_optimization.py` reads (each script reads
its own keys - see `configs/README.md`):

```json
{
  "gc_min": 0.4,
  "gc_max": 0.6,
  "window_size": 50,
  "window_gc_min": 0.25,
  "window_gc_max": 0.8,
  "output_format": "fasta"
}
```

---

## Troubleshooting

### Environment Issues

**Problem:** Environment not found
```bash
# Recreate environment using quick_setup.sh
bash quick_setup.sh
```

**Problem:** Shell not initialized
```bash
# Initialize shell
eval "$(mamba shell hook --shell bash)"
# or: eval "$(conda shell hook --shell bash)"

# Alternative: Use mamba run directly
mamba run -p ./env python scripts/restriction_site_removal.py --input examples/data/sample_gene.fasta
```

**Problem:** Import errors
```bash
# Verify installation
python -c "import dnachisel; print('DNA Chisel version:', dnachisel.__version__)"
```

### MCP Issues

**Problem:** Server not found in Claude Code
```bash
# Check MCP registration
claude mcp list

# Re-add if needed
claude mcp remove DnaChisel
claude mcp add DnaChisel -- $(pwd)/env/bin/python $(pwd)/src/server.py
```

**Problem:** Tools not working
```bash
# Test server directly
eval "$(mamba shell hook --shell bash)"
mamba activate ./env
python src/server.py
```

### Job Issues

**Problem:** Job stuck in pending
```bash
# Check job directory
ls -la jobs/

# View job log
python -c "
from src.jobs.manager import job_manager
print(job_manager.get_job_log('JOB_ID'))
"
```

**Problem:** Job failed
```
Use get_job_log with job_id "JOB_ID" and tail 100 to see error details
```

**Problem:** Jobs accumulating on disk
```bash
# Preview what would be cleaned (dry-run by default, deletes nothing).
# Only terminal jobs (completed/failed/cancelled) older than 30 days qualify.
python scripts/cleanup_jobs.py --older-than-days 30

# Archive reviewed jobs (moves them into a YYYY-MM/<job_id> tree).
# Keep the archive OUTSIDE the repo (or gitignore it): the tool warns when the
# target is inside the repository and not ignored.
python scripts/cleanup_jobs.py --older-than-days 30 --archive-dir ~/dnachisel-job-archive --apply

# Permanent deletion requires the explicit --delete flag
python scripts/cleanup_jobs.py --older-than-days 30 --delete --apply
```

### Common Script Issues

**Problem:** Codon optimization fails with stop codons
- Solution: Use generated sequences instead of sample files for codon optimization
- Example: `python scripts/codon_optimization.py --length 400 --species e_coli`

**Problem:** Manufacturing constraints analysis error
- Issue: `'SpecEvaluation' object has no attribute 'constraint'`
- Status: Known issue in constraint evaluation analysis (optimization still works)

---

## Development

### Running Tests

```bash
# Activate environment
mamba activate ./env

# Run tests
python tests/test_mcp.py

# Expected output:
# 🧪 Testing DnaChisel MCP Server
# ✅ Job manager imports successfully
# ✅ Server imports successfully
# ✅ Restriction site removal completed successfully
# ✅ Job listing works (found 0 jobs)
# ✅ Valid DNA sequence passes validation
# Results: 4/4 tests passed
# 🎉 All tests passed! MCP server is ready.
```

### Starting Dev Server

```bash
# Run the server with the MCP Inspector UI (FastMCP 4.x)
fastmcp dev inspector src/server.py

# Inspect the server headlessly (server info + tool count)
fastmcp inspect src/server.py

# Or drive the MCP Inspector without a browser
npx @modelcontextprotocol/inspector --cli ./env/bin/python src/server.py --method tools/list
```

### Performance Summary

Measured on this host with the bundled demo inputs (720 bp CDS / 363 bp high-GC
sequence) - treat as an order of magnitude, not a guarantee; runtime grows with
sequence length and with the number of constraints.

| Tool Type | Operation | Runtime (demo input) | Memory Usage |
|-----------|-----------|----------------------|--------------|
| **Sync** | Restriction site removal | ~3-4s | Low |
| **Sync** | GC content optimization | ~4-5s | Low |
| **Sync** | Manufacturing constraints | ~4-5s | Low |
| **Submit** | Codon optimization | ~5s (demo) | Medium |
| **Submit** | Comprehensive optimization | ~3-4s (demo) | Medium |
| **Batch** | Multiple files | scales with file count | Scales with files |

---

## License

Based on [DnaChisel](https://github.com/Edinburgh-Genome-Foundry/DnaChisel) by
Edinburgh Genome Foundry. DnaChisel is MIT-licensed; its notice is reproduced
verbatim in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

## Credits

Based on [DnaChisel](https://github.com/Edinburgh-Genome-Foundry/DnaChisel) - DNA optimization library for synthetic biology applications.