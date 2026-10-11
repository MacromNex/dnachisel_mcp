# MCP Scripts - DNA Optimization Tools

Clean, self-contained scripts extracted from verified use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential DNAChisel packages imported
2. **Self-Contained**: Utility functions inlined where possible
3. **Configurable**: Parameters in config files, not hardcoded
4. **MCP-Ready**: Each script has a main function ready for MCP wrapping

## Scripts Overview

| Script | Description | Test Status | Config |
|--------|-------------|-------------|--------|
| `restriction_site_removal.py` | Remove restriction enzyme sites | ✅ Tested | `../configs/restriction_site_removal_config.json` |
| `gc_content_optimization.py` | Optimize GC content for manufacturing | ✅ Tested | `../configs/gc_content_optimization_config.json` |
| `codon_optimization.py` | Optimize codon usage for host organisms | ✅ Tested | `../configs/codon_optimization_config.json` |
| `manufacturing_constraints.py` | Apply DNA synthesis provider constraints | ✅ Tested | `../configs/manufacturing_constraints_config.json` |
| `comprehensive_optimization.py` | Multi-objective optimization | ✅ Tested | `../configs/comprehensive_optimization_config.json` |

## Quick Start

### Prerequisites

```bash
# Activate the environment (prefer mamba over conda)
mamba activate ./env  # or: conda activate ./env
```

### Basic Usage

```bash
# Remove restriction sites
python scripts/restriction_site_removal.py --input examples/data/sample_gene.fasta --output results/no_restrictions.fasta

# Optimize GC content
python scripts/gc_content_optimization.py --input examples/data/high_gc_sequence.fasta --output results/gc_optimized.fasta --gc-min 0.4 --gc-max 0.6

# Optimize codons for E. coli
python scripts/codon_optimization.py --species e_coli --length 300 --output results/codon_optimized.fasta

# Apply Gen9 manufacturing constraints
python scripts/manufacturing_constraints.py --provider gen9 --length 2000 --output results/gen9_compliant.fasta

# Comprehensive optimization
python scripts/comprehensive_optimization.py --species e_coli --gc-target 0.5 --length 800 --output results/comprehensive.fasta
```

### Using Configuration Files

```bash
# With one of the shipped configs (see ../configs/README.md)
python scripts/restriction_site_removal.py \
    --input examples/data/sample_gene.fasta --output results/no_sites.fasta \
    --config configs/restriction_site_removal_config.json

# List available options
python scripts/codon_optimization.py --list-species
python scripts/manufacturing_constraints.py --list-providers
```

## Script Details

### 1. restriction_site_removal.py

**Purpose**: Remove restriction enzyme sites from DNA sequences while maintaining sequence functionality.

**Key Features**:
- Targets a built-in set of 10 enzymes by default (Type IIS cutters plus common
  recognition sites; the list includes the 7 bp cutters AarI and SapI)
- Supports custom enzyme selection
- Configurable enzyme sets (manufacturing, cloning, Type IIS)
- Reports optimization statistics

**Example**:
```bash
python scripts/restriction_site_removal.py \
    --input examples/data/sample_gene.fasta \
    --output results/no_restrictions.fasta \
    --enzyme BsaI --enzyme AarI
```

**Main Function**:
```python
run_restriction_site_removal(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    enzyme_names: Optional[List[str]] = None,
    **kwargs
) -> Dict[str, Any]
```

### 2. gc_content_optimization.py

**Purpose**: Optimize GC content to meet manufacturing constraints and improve sequence stability.

**Key Features**:
- Global and sliding window GC content constraints
- Configurable GC targets and window sizes
- Detailed window analysis reporting
- Multiple optimization presets

**Example**:
```bash
python scripts/gc_content_optimization.py \
    --input examples/data/high_gc_sequence.fasta \
    --output results/gc_optimized.fasta \
    --gc-min 0.4 --gc-max 0.6 \
    --window-size 50
```

**Main Function**:
```python
run_gc_content_optimization(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    gc_min: Optional[float] = None,
    gc_max: Optional[float] = None,
    window_size: Optional[int] = None,
    window_gc_min: Optional[float] = None,
    window_gc_max: Optional[float] = None,
    **kwargs
) -> Dict[str, Any]
```

### 3. codon_optimization.py

**Purpose**: Optimize codon usage for specific host organisms while maintaining protein sequence.

**Key Features**:
- Support for 6 common expression organisms
- Maintains protein sequence integrity
- Detailed codon change analysis
- Partial sequence optimization support

**Example**:
```bash
python scripts/codon_optimization.py \
    --input examples/data/sample_gene.fasta \
    --output results/e_coli_optimized.fasta \
    --species e_coli
```

**Available Species**: e_coli, s_cerevisiae, b_subtilis, h_sapiens, c_elegans, d_melanogaster

**Main Function**:
```python
run_codon_optimization(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    species: Optional[str] = None,
    location: Optional[Tuple[int, int, int]] = None,
    protein_length: Optional[int] = None,
    **kwargs
) -> Dict[str, Any]
```

### 4. manufacturing_constraints.py

**Purpose**: Optimize DNA sequences to meet DNA synthesis provider constraints.

**Key Features**:
- Support for 4 major synthesis providers (Gen9, IDT, Twist, GenScript)
- Provider-specific constraint sets
- Restriction site, homopolymer, and GC content constraints
- Detailed violation analysis

**Example**:
```bash
python scripts/manufacturing_constraints.py \
    --input examples/data/sample_gene.fasta \
    --output results/gen9_compliant.fasta \
    --provider gen9
```

**Available Providers**: gen9, idtdna, twist, genscript

**Main Function**:
```python
run_manufacturing_constraints(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    provider: Optional[str] = None,
    sequence_length: Optional[int] = None,
    **kwargs
) -> Dict[str, Any]
```

### 5. comprehensive_optimization.py

**Purpose**: Multi-objective optimization combining codon optimization, GC content, restriction sites, and manufacturing constraints.

**Key Features**:
- Combines all optimization types
- Multi-phase optimization (constraints then objectives)
- Comprehensive protein sequence verification
- Configurable optimization presets

**Example**:
```bash
python scripts/comprehensive_optimization.py \
    --input examples/data/sample_gene.fasta \
    --output results/fully_optimized.fasta \
    --species e_coli \
    --gc-target 0.5
```

**Main Function**:
```python
run_comprehensive_optimization(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    species: Optional[str] = None,
    gc_target: Optional[float] = None,
    coding_regions: Optional[List[Tuple[int, int, int]]] = None,
    protein_length: Optional[int] = None,
    **kwargs
) -> Dict[str, Any]
```

## Shared Library

The `lib/` directory contains shared utilities:

```python
# Import shared functions
from scripts.lib import load_fasta, save_fasta, validate_dna_sequence
from scripts.lib import analyze_gc_windows, analyze_codon_changes
```

### Available Modules:
- `lib/io.py`: File I/O operations (FASTA, JSON)
- `lib/utils.py`: General utilities (validation, reverse complement)
- `lib/analysis.py`: Sequence analysis functions

## Configuration

Configuration files in `../configs/` contain:
- Default parameters for each script (these are read and take effect)
- Optimization presets, provider-specific constraints and species information
  (**present in the JSON but not yet wired into the scripts** - see
  `../configs/README.md`)

**Example config usage**:
```bash
python scripts/restriction_site_removal.py \
    --input examples/data/sample_gene.fasta --output results/no_sites.fasta \
    --config configs/restriction_site_removal_config.json
```

## Output Format

All scripts return standardized output dictionaries:

```python
{
    "result": "ATCGATCG...",  # Optimized DNA sequence
    "output_file": "path/to/output.fasta",  # Output file path (if saved)
    "metadata": {
        "tool": "script_name",
        "input_source": "input_file_path",
        "config": {...}
    },
    "statistics": {
        "sequence_length": 1000,
        "nucleotide_changes": 50,
        "change_percentage": 5.0,
        "optimization_successful": True,
        # Script-specific statistics...
    }
}
```

## For MCP Integration (Step 6)

Each script is designed for easy MCP tool wrapping:

```python
# Example MCP tool wrapper
@mcp.tool()
def remove_restriction_sites(input_file: str, output_file: str = None, enzyme_names: list = None):
    """Remove restriction enzyme sites from DNA sequences."""
    return run_restriction_site_removal(input_file, output_file, enzyme_names=enzyme_names)
```

## Error Handling

All scripts include comprehensive error handling:
- Input validation (file existence, sequence format)
- DNA sequence validation (valid nucleotides)
- Parameter validation (ranges, choices)
- Optimization failure handling
- Clear error messages for debugging

## Testing

Run the test commands from the project root:

```bash
# Test individual scripts
python scripts/restriction_site_removal.py --input examples/data/sample_gene.fasta --output results/test.fasta
python scripts/gc_content_optimization.py --input examples/data/high_gc_sequence.fasta --output results/test.fasta --gc-min 0.4 --gc-max 0.6
python scripts/codon_optimization.py --species e_coli --length 300 --output results/test.fasta
```

## Troubleshooting

### Common Issues:

1. **Import errors**: Ensure DNA Chisel environment is activated
   ```bash
   mamba activate ./env
   ```

2. **File not found**: Use absolute paths or run from project root
   ```bash
   python scripts/restriction_site_removal.py --input $(pwd)/examples/data/sample_gene.fasta
   ```

3. **Sequence validation errors**: Ensure input contains only A, T, G, C nucleotides

4. **Configuration errors**: Validate JSON syntax in config files

### Getting Help:

```bash
# Show script help
python scripts/restriction_site_removal.py --help

# List available options
python scripts/codon_optimization.py --list-species
python scripts/manufacturing_constraints.py --list-providers
```

## Dependencies

### Essential Dependencies:
- `dnachisel`: Core optimization engine
- `dnachisel.biotools`: Sequence analysis tools
- Python standard library: `argparse`, `pathlib`, `json`, `typing`, `sys`

### Optional Dependencies:
- Configuration files (JSON)
- Input data files (FASTA)

## License

Same license as DNA Chisel. These scripts are derivatives of the original DNA Chisel use cases, simplified and optimized for MCP integration.