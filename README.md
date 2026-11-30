# DnaChisel MCP

**DNA sequence optimization for expression and synthesis via Docker**

An MCP (Model Context Protocol) server built on the [DNA Chisel](https://github.com/Edinburgh-Genome-Foundry/DnaChisel) library for optimizing DNA sequences under biological and manufacturing constraints:
- Remove restriction enzyme sites from DNA sequences
- Optimize GC content with sliding-window targets
- Codon-optimize sequences for organisms such as E. coli, S. cerevisiae, and H. sapiens
- Check sequences against synthesis provider constraints (homopolymers, GC limits, forbidden sequences)
- Run codon, comprehensive, and batch optimizations as background jobs with full job tracking

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/dnachisel_mcp:latest
claude mcp add dnachisel -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/dnachisel_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/dnachisel_mcp.git
cd dnachisel_mcp
docker build -t dnachisel_mcp:latest .
claude mcp add dnachisel -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` dnachisel_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.

**Requirements:**
- Docker
- Claude Code installed
- Git (for Approach 2, to clone the repository)

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'dnachisel' in the output
```

In Claude Code, you can now use all 14 DnaChisel tools:
- `remove_restriction_sites` — Remove restriction enzyme sites from DNA sequences
- `optimize_gc_content` — Optimize GC content in DNA sequences for manufacturing constraints (*known issue, see Troubleshooting*)
- `apply_manufacturing_constraints` — Apply manufacturing constraints for DNA synthesis providers (*known issue, see Troubleshooting*)
- `submit_codon_optimization` — Submit codon optimization for background processing
- `submit_comprehensive_optimization` — Submit comprehensive DNA optimization for background processing
- `submit_batch_restriction_site_removal` — Submit batch restriction site removal for multiple files
- `submit_batch_gc_optimization` — Submit batch GC content optimization for multiple files
- `validate_dna_sequence` — Validate a DNA sequence for compatibility with optimization tools
- `get_optimization_presets` — Get available optimization presets and configurations
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts (restriction sites, GC content, codon optimization, manufacturing constraints, comprehensive optimization)
  - MCP server installation options and Gemini CLI configuration
  - Available tools and their parameters
  - Example workflows, demo data, and configuration files
  - Troubleshooting, development, and performance summary

---

## Usage Examples

Once registered, you can use the DnaChisel tools directly in Claude Code. Here are some common workflows:

### Example 1: Restriction Site Removal

```
I have a DNA sequence in /path/to/gene.fasta. Can you use remove_restriction_sites to remove EcoRI, BamHI, and XhoI sites, save the result to /path/to/results/gene_clean.fasta, and report how many nucleotides were changed?
```

### Example 2: Default Enzyme Set

```
Use remove_restriction_sites on /path/to/construct.fasta with the default enzyme set, and tell me the initial and final number of violations.
```

### Example 3: Codon Optimization in the Background

```
I have a coding sequence in /path/to/cds.fasta (length divisible by 3). Can you submit it for codon optimization for E. coli using submit_codon_optimization with output_dir /path/to/results/codon_opt/, then track the job and summarize the result when it completes?
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**Codon optimization fails with "Sequence length ... not divisible by 3"?**
- Codon optimization needs a coding sequence whose length is a multiple of 3. The bundled `examples/data/sample_gene.fasta` (731 bp) does not qualify.

**`optimize_gc_content` fails with "Unable to serialize unknown type: numpy.bool"?**
- Known issue: the script returns a NumPy boolean that the MCP layer cannot serialize.

**`apply_manufacturing_constraints` returns `'SpecEvaluation' object has no attribute 'constraint'`?**
- Known issue with dnachisel 3.2.16: the tool returns an error whenever the sequence has constraint violations.

---

## License

Based on [DnaChisel](https://github.com/Edinburgh-Genome-Foundry/DnaChisel) by Edinburgh Genome Foundry — MIT License
