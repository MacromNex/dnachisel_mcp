# Configuration Files - DNA Optimization Scripts

Configuration files for MCP DNA optimization scripts providing default parameters, presets, and customization options.

## Configuration Files Overview

| Config File | Script | Presets | Size | Description |
|-------------|--------|---------|------|-------------|
| `restriction_site_removal_config.json` | `restriction_site_removal.py` | 4 enzyme sets | 0.7KB | Enzyme sets and optimization settings |
| `gc_content_optimization_config.json` | `gc_content_optimization.py` | 3 presets | 0.8KB | GC content targets and window settings |
| `codon_optimization_config.json` | `codon_optimization.py` | 6 species | 1.3KB | Species info and optimization settings |
| `manufacturing_constraints_config.json` | `manufacturing_constraints.py` | 4 providers | 1.9KB | DNA synthesis provider constraints |
| `comprehensive_optimization_config.json` | `comprehensive_optimization.py` | 5 presets | 2.0KB | Multi-objective optimization settings |
| `default_config.json` | All scripts | Template | 1.4KB | Global defaults and metadata template |

## Usage

### Basic Usage
```bash
python scripts/restriction_site_removal.py --config configs/restriction_site_removal_config.json \
    --input examples/data/sample_gene.fasta --output results/no_sites.fasta
```

### Custom Configuration
```bash
# Copy and modify an existing config.
# NOTE: the copy lands inside the tracked configs/ directory - delete it
# afterwards or add it to .gitignore if you do not want to commit it.
cp configs/restriction_site_removal_config.json configs/my_custom_config.json
python scripts/restriction_site_removal.py \
    --config configs/my_custom_config.json \
    --input examples/data/sample_gene.fasta --output results/my_output.fasta
```

## Configuration File Details

### 1. restriction_site_removal_config.json

**Purpose**: Configure enzyme targeting for restriction site removal.

**Key Sections**:
- `default_enzymes`: List of enzymes to target by default
- `max_enzymes`: Maximum number of enzymes to process (performance limit)
- `enzyme_sets`: Predefined enzyme collections
- `optimization`: General optimization parameters

**Enzyme Sets Available**:
```json
{
  "manufacturing": ["BsaI", "BsmBI", "AarI", "BbsI", "BtgZI"],
  "cloning_common": ["EcoRI", "HindIII", "BamHI", "XhoI", "SacI", "KpnI"],
  "type_iis": ["BsaI", "BsmBI", "BbsI", "SapI", "BtgZI", "AarI"],
  "six_bp_cutters": ["EcoRI", "HindIII", "BamHI", "XhoI", "SacI", "KpnI", "NotI", "XbaI"]
}
```

**Example Custom Config**:
```json
{
  "default_enzymes": ["EcoRI", "HindIII", "BamHI"],
  "max_enzymes": 5,
  "optimization": {
    "random_seed": 123
  }
}
```

### 2. gc_content_optimization_config.json

**Purpose**: Configure GC content optimization parameters and presets.

**Key Sections**:
- `gc_min`/`gc_max`: Global GC content targets
- `window_size`: Sliding window size for local GC analysis
- `window_gc_min`/`window_gc_max`: Window-specific GC limits
- `presets`: Predefined GC optimization profiles

**Available Presets**:
```json
{
  "manufacturing_standard": {
    "gc_min": 0.4, "gc_max": 0.6,
    "window_gc_min": 0.25, "window_gc_max": 0.8
  },
  "strict_manufacturing": {
    "gc_min": 0.45, "gc_max": 0.55,
    "window_gc_min": 0.3, "window_gc_max": 0.75
  },
  "relaxed": {
    "gc_min": 0.3, "gc_max": 0.7,
    "window_gc_min": 0.2, "window_gc_max": 0.85
  }
}
```

**Example Custom Config**:
```json
{
  "gc_min": 0.35,
  "gc_max": 0.65,
  "window_size": 100,
  "window_gc_min": 0.2,
  "window_gc_max": 0.85
}
```

### 3. codon_optimization_config.json

**Purpose**: Configure species selection and codon optimization settings.

**Key Sections**:
- `species`: Default target organism
- `available_species`: List of supported organisms
- `species_info`: Detailed information about each organism
- `optimization`: Codon optimization parameters

**Supported Species**:
```json
{
  "e_coli": "Escherichia coli - Bacterial expression",
  "s_cerevisiae": "Saccharomyces cerevisiae - Yeast expression",
  "b_subtilis": "Bacillus subtilis - Alternative bacterial",
  "h_sapiens": "Homo sapiens - Mammalian expression",
  "c_elegans": "Caenorhabditis elegans - Nematode model",
  "d_melanogaster": "Drosophila melanogaster - Fruit fly model"
}
```

**Example Custom Config**:
```json
{
  "species": "h_sapiens",
  "default_protein_length": 500,
  "optimization": {
    "preserve_start_codon": true,
    "preserve_stop_codon": true,
    "random_seed": 42
  }
}
```

### 4. manufacturing_constraints_config.json

**Purpose**: Configure DNA synthesis provider constraints and specifications.

**Key Sections**:
- `default_provider`: Default synthesis provider
- `available_providers`: List of supported providers
- `providers`: Detailed constraints for each provider

**Supported Providers**:

**Gen9 Biosystems**:
```json
{
  "restrictions": ["BsaI_site", "AarI_site"],
  "homopolymers": {"A": 9, "T": 9, "G": 6, "C": 6},
  "gc_global": [0.40, 0.65],
  "gc_window": [0.25, 0.80, 100],
  "max_length": 10000
}
```

**IDT DNA**:
```json
{
  "restrictions": ["BsaI_site", "BsmBI_site", "BbsI_site"],
  "homopolymers": {"A": 6, "T": 6, "G": 6, "C": 6},
  "gc_global": [0.25, 0.75],
  "gc_window": [0.15, 0.85, 50],
  "max_length": 3000
}
```

**Example Custom Provider**:
```json
{
  "providers": {
    "custom_provider": {
      "name": "Custom Synthesis",
      "restrictions": ["BsaI_site"],
      "homopolymers": {"A": 8, "T": 8, "G": 8, "C": 8},
      "gc_global": [0.3, 0.7],
      "gc_window": [0.2, 0.8, 75]
    }
  }
}
```

### 5. comprehensive_optimization_config.json

**Purpose**: Configure multi-objective optimization combining all optimization types.

**Key Sections**:
- `species`: Target organism for codon optimization
- `gc_target`: Target GC content
- `manufacturing_constraints`: Manufacturing requirements
- `optimization_weights`: Relative importance of objectives
- `presets`: Complete optimization profiles

**Available Presets**:
```json
{
  "bacterial_expression": {
    "species": "e_coli",
    "gc_target": 0.5,
    "manufacturing_provider": "gen9"
  },
  "yeast_expression": {
    "species": "s_cerevisiae",
    "gc_target": 0.45,
    "manufacturing_provider": "idtdna"
  },
  "mammalian_expression": {
    "species": "h_sapiens",
    "gc_target": 0.5,
    "manufacturing_provider": "twist"
  },
  "high_gc_optimization": {
    "species": "e_coli",
    "gc_target": 0.65,
    "manufacturing_provider": "gen9"
  },
  "low_gc_optimization": {
    "species": "e_coli",
    "gc_target": 0.35,
    "manufacturing_provider": "idtdna"
  }
}
```

**Optimization Weights**:
```json
{
  "optimization_weights": {
    "codon_optimization": 1.0,
    "gc_content": 1000,
    "manufacturing_compliance": 1.0,
    "translation_preservation": 10000
  }
}
```

### 6. default_config.json

**Purpose**: Template with global defaults and metadata for all scripts.

**Key Sections**:
- `global_settings`: Common parameters for all scripts
- `sequence_defaults`: DNA sequence validation settings
- `output_settings`: Output file formatting
- `optimization_settings`: General optimization parameters
- `logging`: Logging configuration
- `paths`: Default directory paths

**Example Usage**:
```bash
# Override specific parameters on top of a config
python scripts/gc_content_optimization.py \
    --config configs/gc_content_optimization_config.json \
    --gc-min 0.4 --gc-max 0.6 \
    --input examples/data/high_gc_sequence.fasta --output results/gc_optimized.fasta
```

## Creating Custom Configurations

### 1. Copy Existing Config
```bash
# (untracked copy - see the note above)
cp configs/restriction_site_removal_config.json configs/my_restriction_config.json
```

### 2. Edit Configuration
```json
{
  "default_enzymes": ["EcoRI", "BamHI", "HindIII"],
  "max_enzymes": 5,
  "enzyme_sets": {
    "my_cloning_set": ["EcoRI", "BamHI", "HindIII", "XhoI"]
  }
}
```

### 3. Use Custom Config
```bash
python scripts/restriction_site_removal.py \
    --config configs/my_restriction_config.json \
    --input examples/data/sample_gene.fasta \
    --output results/my_output.fasta
```

## Configuration Validation

The scripts validate the config file at load time:
- the file must exist and contain valid JSON
- the top level must be a JSON object
- parameter ranges/choices that have CLI flags are validated (e.g. GC content
  0-1, `--provider`/`--species` choices)
- `output_format` must be `"fasta"` (only FASTA output is implemented; anything
  else is rejected instead of being silently ignored)
- the **type** of every key a script actually reads is checked (numbers / lists /
  strings), and numeric keys must be `>= 1`
- `comprehensive_optimization.py` rejects three keys it does not implement rather
  than ignoring them: `manufacturing_provider` (it always applies its own
  built-in constraint set - use `manufacturing_constraints.py` for per-provider
  constraints), `verify_translation` (protein preservation is always verified)
  and any `optimization_phases` other than `["constraints", "objectives"]`

Keys the scripts do not read are ignored silently. `_description` / `_source`
are metadata only, and the richer `presets` / `enzyme_sets` / `providers` /
`species_info` / `optimization*` / `validation` blocks are **not yet wired**
into the scripts (there is no `--preset` flag). The same applies to
`default_config.json` as a whole: no script reads it.

**Common Validation Errors**:
```bash
# Invalid JSON syntax
❌ Error: Invalid JSON in config file: Expecting ',' delimiter

# Invalid GC range
❌ Error: Invalid global GC content range. Must be 0 <= gc_min <= gc_max <= 1

# Unknown species
❌ Error: Species 'unknown_species' not available. Choose from: [e_coli, s_cerevisiae, ...]
```

## Configuration Priority

Parameters are applied in this order (highest to lowest priority):
1. Command-line arguments
2. Custom configuration file (via `--config`)
3. Script default configuration (`DEFAULT_CONFIG` inside each script)

There is no separate global-default layer: `default_config.json` is a template
that no script reads (see Configuration Validation).

**Example**:
```bash
# gc_min from the config is 0.4, but the CLI flag wins -> 0.45.
# (A '#' comment may not follow a trailing '\' - it would break the continuation.)
python scripts/gc_content_optimization.py \
    --config configs/gc_content_optimization_config.json \
    --gc-min 0.45 \
    --input examples/data/high_gc_sequence.fasta --output results/gc_optimized.fasta
```

## Environment Variables

Not implemented yet: the scripts do not read any `DNACHISEL_*` environment
variables. Pass options as CLI flags or via `--config` instead.

## Best Practices

### 1. Reuse Config Files for Common Tasks
```bash
# Note: there is no --preset flag; pass the values as CLI flags
python scripts/gc_content_optimization.py \
    --config configs/gc_content_optimization_config.json \
    --gc-min 0.4 --gc-max 0.6 \
    --input examples/data/high_gc_sequence.fasta --output results/gc_optimized.fasta
```

### 2. Version Your Configurations
```bash
# Keep configurations under version control
configs/
├── v1.0/
│   ├── production_config.json
│   └── testing_config.json
└── v1.1/
    └── updated_production_config.json
```

### 3. Document Custom Configurations
```json
{
  "_description": "Custom configuration for plasmid cloning",
  "_author": "Lab Name",
  "_version": "1.0",
  "_date": "2025-12-25",

  "default_enzymes": ["EcoRI", "BamHI"],
  "optimization": {
    "random_seed": 42
  }
}
```

### 4. Test Configurations
```bash
# Validate configuration by loading it (bad JSON/keys abort with ❌ + exit 1)
python scripts/restriction_site_removal.py \
    --config configs/restriction_site_removal_config.json \
    --input examples/data/sample_gene.fasta --output results/config_check.fasta
```

## Troubleshooting

### Common Issues:

1. **JSON Syntax Errors**: Use a JSON validator or pretty-print tool
   ```bash
   python -m json.tool configs/my_config.json
   ```

2. **Missing Required Fields**: Check against default configurations

3. **Invalid Parameter Ranges**: Ensure values are within valid ranges

4. **File Path Issues**: Use absolute paths in configurations
   ```json
   {
     "paths": {
       "data_dir": "/absolute/path/to/data"
     }
   }
   ```

## Configuration Schema

All configuration files follow these general principles:
- Use lowercase with underscores for parameter names
- Include `_description` field for documentation
- Group related parameters in sections
- Provide reasonable defaults
- Include validation ranges and options

For detailed parameter documentation, see the individual script documentation and the `default_config.json` template.