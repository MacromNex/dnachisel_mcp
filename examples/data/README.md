# Example Data Files for DNA Chisel MCP

This directory contains sample DNA sequences for testing the DNA Chisel use cases.

## Files Description

### GenBank Files
- `example_sequence.gbk` - Example sequence with annotations from DnaChisel repository
- `record.gb` - Multi-objective optimization example from DnaChisel repository

### FASTA Files
- `sample_gene.fasta` - Sample coding sequence with restriction sites and suboptimal codons
  - Contains BsaI sites, homopolymers, and non-optimal codon usage
  - Length: ~720 bp (coding sequence)
  - Suitable for testing all optimization use cases

- `high_gc_sequence.fasta` - High GC content sequence for GC optimization testing
  - 363 bp, 100% GC (every base is G or C)
  - Short GC-rich repeats (longest homopolymer run: 5 bp)
  - Suitable for testing GC content constraints

## Usage Examples

### Test Restriction Site Removal
```bash
python examples/use_case_1_restriction_site_removal.py --input examples/data/sample_gene.fasta
```

### Test GC Content Optimization
```bash
python examples/use_case_2_gc_content_optimization.py --input examples/data/high_gc_sequence.fasta --gc-min 0.4 --gc-max 0.6
```

### Test Codon Optimization
```bash
python examples/use_case_3_codon_optimization.py --input examples/data/sample_gene.fasta --species e_coli
```

### Test Manufacturing Constraints
```bash
python examples/use_case_4_manufacturing_constraints.py --input examples/data/sample_gene.fasta --provider gen9
```

### Test Comprehensive Optimization
```bash
python examples/use_case_5_comprehensive_optimization.py --input examples/data/sample_gene.fasta --species e_coli
```

## Data Sources

- `record.gb` is copied verbatim from DnaChisel's
  `examples/manuscript_examples/B_multiobjectives/record.gb` (10247 bp, linear;
  a *Saccharomyces cerevisiae* S288C chromosome-IV region, 2 features)
- `example_sequence.gbk` comes from a **different** upstream file,
  `DnaChisel/.../data/example_sequence.gbk` (4720 bp, circular; 16 features).
  It is **not** the same sequence as `record.gb`
- FASTA files are custom-generated test sequences designed to demonstrate specific optimization challenges