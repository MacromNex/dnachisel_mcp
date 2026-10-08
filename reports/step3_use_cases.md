# Step 3: Use Cases Report

## Scan Information
- **Scan Date**: 2025-12-25
- **Filter Applied**: DNA sequence optimization, codon harmonization, restriction site management, GC content optimization, DNA manufacturing constraints
- **Python Version**: 3.12.12
- **Environment Strategy**: Single environment (./env)

## Use Cases

### UC-001: Restriction Site Removal
- **Description**: Remove restriction enzyme recognition sites from DNA sequences for cloning and manufacturing compatibility
- **Script Path**: `examples/use_case_1_restriction_site_removal.py`
- **Complexity**: Simple
- **Priority**: High
- **Environment**: `./env`
- **Source**: `repo/DnaChisel/examples/common_scenarios/sequence_without_restriction_sites.py`, README.rst

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_file | file | Input DNA sequence (FASTA format) | --input, -i |
| enzyme_names | list | Specific enzymes to avoid (optional) | --enzyme, -e |
| length | int | Random sequence length if no input | --length, -l |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| optimized_sequence | file | DNA sequence without restriction sites (FASTA) |
| summary_report | console | Constraint satisfaction summary |

**Example Usage:**
```bash
python examples/use_case_1_restriction_site_removal.py --input examples/data/sample_gene.fasta
python examples/use_case_1_restriction_site_removal.py --enzyme BsaI --enzyme BsmBI
```

**Example Data**: `examples/data/sample_gene.fasta`

---

### UC-002: GC Content Optimization
- **Description**: Optimize global and local GC content to meet synthesis provider requirements and improve sequence stability
- **Script Path**: `examples/use_case_2_gc_content_optimization.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env`
- **Source**: `repo/DnaChisel/examples/common_scenarios/plasmid_optimization.py`, pyproject.toml constraints

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_file | file | Input DNA sequence (FASTA format) | --input, -i |
| gc_min | float | Minimum global GC content (0-1) | --gc-min |
| gc_max | float | Maximum global GC content (0-1) | --gc-max |
| window_size | int | Sliding window size for local analysis | --window-size |
| window_gc_min | float | Minimum window GC content | --window-gc-min |
| window_gc_max | float | Maximum window GC content | --window-gc-max |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| optimized_sequence | file | GC-optimized DNA sequence (FASTA) |
| gc_analysis | console | GC content statistics before/after |

**Example Usage:**
```bash
python examples/use_case_2_gc_content_optimization.py --input examples/data/high_gc_sequence.fasta --gc-min 0.4 --gc-max 0.6
python examples/use_case_2_gc_content_optimization.py --gc-min 0.4 --gc-max 0.6 --window-size 50
```

**Example Data**: `examples/data/high_gc_sequence.fasta`

---

### UC-003: Codon Optimization
- **Description**: Optimize codon usage for specific host organisms to improve protein expression while maintaining amino acid sequence
- **Script Path**: `examples/use_case_3_codon_optimization.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env`
- **Source**: `repo/DnaChisel/examples/common_scenarios/gene_domestication.py`, README.rst codon optimization section

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_file | file | Input coding DNA sequence (FASTA format) | --input, -i |
| species | str | Target organism (e_coli, s_cerevisiae, h_sapiens, etc.) | --species, -s |
| start | int | Start position for partial optimization | --start |
| end | int | End position for partial optimization | --end |
| strand | int | DNA strand (1 or -1) | --strand |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| optimized_sequence | file | Codon-optimized DNA sequence (FASTA) |
| protein_verification | console | Confirmation that protein sequence is maintained |
| optimization_stats | console | Number and percentage of codon changes |

**Example Usage:**
```bash
python examples/use_case_3_codon_optimization.py --input examples/data/sample_gene.fasta --species e_coli
python examples/use_case_3_codon_optimization.py --species h_sapiens --start 100 --end 499
```

**Example Data**: `examples/data/sample_gene.fasta`

---

### UC-004: Manufacturing Constraints
- **Description**: Apply DNA synthesis provider-specific constraints including restriction sites, homopolymers, and GC content limits
- **Script Path**: `examples/use_case_4_manufacturing_constraints.py`
- **Complexity**: Medium
- **Priority**: High
- **Environment**: `./env`
- **Source**: `repo/DnaChisel/examples/common_scenarios/plasmid_optimization.py`, Gen9 constraints documentation

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_file | file | Input DNA sequence (FASTA format) | --input, -i |
| provider | str | Synthesis provider (gen9, idtdna, twist, genscript) | --provider, -p |
| length | int | Random sequence length if no input | --length, -l |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| compliant_sequence | file | Provider-compliant DNA sequence (FASTA) |
| constraint_report | console | Detailed constraint violation analysis |
| optimization_stats | console | Number of changes made and success status |

**Example Usage:**
```bash
python examples/use_case_4_manufacturing_constraints.py --input examples/data/sample_gene.fasta --provider gen9
python examples/use_case_4_manufacturing_constraints.py --provider twist --length 2000
```

**Example Data**: `examples/data/sample_gene.fasta`

---

### UC-005: Comprehensive Optimization
- **Description**: Complete DNA optimization workflow combining codon optimization, GC content tuning, restriction site removal, and manufacturing constraints
- **Script Path**: `examples/use_case_5_comprehensive_optimization.py`
- **Complexity**: Complex
- **Priority**: High
- **Environment**: `./env`
- **Source**: Integration of all previous use cases, `repo/DnaChisel/examples/common_scenarios/plasmid_optimization.py`

**Inputs:**
| Name | Type | Description | Parameter |
|------|------|-------------|----------|
| input_file | file | Input DNA sequence with coding regions (FASTA format) | --input, -i |
| species | str | Target organism for codon optimization | --species, -s |
| gc_target | float | Target GC content (0-1) | --gc-target |
| coding_start | int | Start positions of coding regions | --coding-start |
| coding_end | int | End positions of coding regions | --coding-end |
| coding_strand | int | Strand orientation for coding regions | --coding-strand |

**Outputs:**
| Name | Type | Description |
|------|------|-------------|
| optimized_sequence | file | Fully optimized DNA sequence (FASTA) |
| comprehensive_report | console | Complete optimization summary with all metrics |
| protein_verification | console | Verification that all protein sequences are maintained |

**Example Usage:**
```bash
python examples/use_case_5_comprehensive_optimization.py --input examples/data/sample_gene.fasta --species e_coli --gc-target 0.5
python examples/use_case_5_comprehensive_optimization.py --species s_cerevisiae --coding-start 0 --coding-end 1200
```

**Example Data**: `examples/data/sample_gene.fasta`

---

## Summary

| Metric | Count |
|--------|-------|
| Total Use Cases Created | 5 |
| Scripts Created | 5 |
| High Priority | 5 |
| Medium Priority | 0 |
| Low Priority | 0 |
| Demo Data Files Copied | 4 |
| All Scripts Executable | ✅ |

## Use Case Classification by DNA Optimization Type

### DNA Sequence Optimization
- UC-001: Restriction Site Removal ✅
- UC-002: GC Content Optimization ✅
- UC-005: Comprehensive Optimization ✅

### Codon Harmonization
- UC-003: Codon Optimization ✅
- UC-005: Comprehensive Optimization ✅

### Restriction Site Management
- UC-001: Restriction Site Removal ✅
- UC-004: Manufacturing Constraints ✅
- UC-005: Comprehensive Optimization ✅

### GC Content Optimization
- UC-002: GC Content Optimization ✅
- UC-004: Manufacturing Constraints ✅
- UC-005: Comprehensive Optimization ✅

### DNA Manufacturing Constraints
- UC-004: Manufacturing Constraints ✅
- UC-005: Comprehensive Optimization ✅

## Demo Data Index

| Source | Destination | Description |
|--------|-------------|-------------|
| `repo/DnaChisel/examples/common_scenarios/data/example_sequence.gbk` | `examples/data/example_sequence.gbk` | GenBank example with annotations |
| `repo/DnaChisel/examples/manuscript_examples/B_multiobjectives/record.gb` | `examples/data/record.gb` | Multi-objective optimization example |
| **Created** | `examples/data/sample_gene.fasta` | Sample coding sequence with restriction sites, homopolymers, and suboptimal codons (720 bp) |
| **Created** | `examples/data/high_gc_sequence.fasta` | High GC content sequence for testing GC optimization (~400 bp) |
| **Created** | `examples/data/README.md` | Comprehensive data file documentation |

## Supported Organisms for Codon Optimization
- **E. coli** (e_coli) - Primary bacterial host
- **S. cerevisiae** (s_cerevisiae) - Yeast expression
- **B. subtilis** (b_subtilis) - Alternative bacterial host
- **H. sapiens** (h_sapiens) - Human cell expression
- **C. elegans** (c_elegans) - Nematode model
- **D. melanogaster** (d_melanogaster) - Drosophila model

## Supported DNA Synthesis Providers
- **Gen9** - BsaI/AarI sites, 9+A/T and 6+G/C homopolymers, 40-65% GC
- **IDT DNA** - BsaI/BsmBI/BbsI sites, 6+ homopolymers, 25-75% GC
- **Twist Bioscience** - Type IIS sites, 8+A/T and 5+G/C homopolymers, 30-70% GC
- **GenScript** - BsaI/BsmBI/BbsI sites, 6+ homopolymers, 30-70% GC

## Implementation Notes
- All scripts are standalone with comprehensive CLI interfaces
- Error handling and input validation included in all use cases
- Progress reporting integrated using DNA Chisel's built-in progress logging
- Example data designed to demonstrate common optimization challenges
- Scripts support both file input and random sequence generation for testing
- Protein sequence verification included for all coding sequence optimizations
- Detailed constraint and objective reporting for transparency