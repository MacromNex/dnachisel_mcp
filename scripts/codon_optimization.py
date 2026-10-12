#!/usr/bin/env python3
"""
Script: codon_optimization.py
Description: Optimize codon usage for specific host organisms while maintaining protein sequence

Original Use Case: examples/use_case_3_codon_optimization.py
Dependencies Removed: None (minimal dependencies already)
Dependencies Minimized: Only essential dnachisel imports

Usage:
    python scripts/codon_optimization.py --input <input_file> --output <output_file> --species <species>

Example:
    python scripts/codon_optimization.py --input examples/data/sample_gene.fasta --output results/codon_optimized.fasta --species e_coli
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
from pathlib import Path
from typing import Union, Optional, Dict, Any, Tuple
import json
import sys

# Essential DNAChisel imports
from dnachisel import (
    DnaOptimizationProblem,
    CodonOptimize,
    EnforceTranslation,
    random_protein_sequence,
    reverse_translate,
    translate
)

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "species": "e_coli",
    "available_species": [
        "e_coli", "s_cerevisiae", "b_subtilis",
        "h_sapiens", "c_elegans", "d_melanogaster"
    ],
    "default_protein_length": 400,
    "output_format": "fasta",
    "verify_translation": True
}

# ==============================================================================
# Inlined Utility Functions (simplified from repo)
# ==============================================================================
def load_fasta(file_path: Path) -> str:
    """Load DNA sequence from FASTA file."""
    try:
        with open(file_path, 'r') as f:
            content = f.read().strip()
            if content.startswith('>'):
                lines = content.split('\n')
                sequence = ''.join(lines[1:]).replace(' ', '').replace('\n', '')
            else:
                sequence = content.replace('\n', '').replace(' ', '')

            # Validate DNA sequence
            valid_chars = set('ATCG')
            if not all(c.upper() in valid_chars for c in sequence):
                raise ValueError("Invalid DNA sequence - contains non-ATCG characters")

            return sequence.upper()
    except Exception as e:
        raise FileNotFoundError(f"Could not load sequence from {file_path}: {e}")

def save_fasta(sequence: str, file_path: Path, header: str = "codon_optimized_sequence") -> None:
    """Save DNA sequence to FASTA file."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(f">{header}\n")
        # Write sequence in 80 character lines
        for i in range(0, len(sequence), 80):
            f.write(sequence[i:i+80] + '\n')

def validate_coding_sequence(sequence: str) -> Dict[str, Any]:
    """Validate and analyze a coding DNA sequence."""
    validation = {
        "is_valid_length": len(sequence) % 3 == 0,
        "length": len(sequence),
        "codons": len(sequence) // 3,
        "has_internal_stops": False,
        "internal_stop_count": 0,
        "can_translate": False,
        "protein_sequence": None,
        "warnings": []
    }

    if not validation["is_valid_length"]:
        validation["warnings"].append(f"Sequence length ({len(sequence)}) not divisible by 3")
        return validation

    try:
        protein = translate(sequence)
        validation["can_translate"] = True
        validation["protein_sequence"] = protein

        # Check for internal stop codons (excluding final stop)
        internal_stops = protein[:-1].count('*')
        if internal_stops > 0:
            validation["has_internal_stops"] = True
            validation["internal_stop_count"] = internal_stops
            validation["warnings"].append(f"Found {internal_stops} internal stop codon(s)")

    except Exception as e:
        validation["warnings"].append(f"Translation failed: {e}")

    return validation

def analyze_codon_changes(original: str, optimized: str) -> Dict[str, Any]:
    """Analyze codon-level changes between sequences."""
    if len(original) != len(optimized) or len(original) % 3 != 0:
        return {"error": "Sequences must be same length and divisible by 3"}

    analysis = {
        "total_codons": len(original) // 3,
        "changed_codons": 0,
        "nucleotide_changes": 0,
        "codon_changes": [],
        "amino_acid_changes": 0
    }

    # Analyze codon by codon
    for i in range(0, len(original), 3):
        orig_codon = original[i:i+3]
        opt_codon = optimized[i:i+3]

        if orig_codon != opt_codon:
            analysis["changed_codons"] += 1

            # Count nucleotide changes within this codon
            codon_nt_changes = sum(1 for a, b in zip(orig_codon, opt_codon) if a != b)
            analysis["nucleotide_changes"] += codon_nt_changes

            # Check amino acid change
            try:
                orig_aa = translate(orig_codon)
                opt_aa = translate(opt_codon)
                if orig_aa != opt_aa:
                    analysis["amino_acid_changes"] += 1

                analysis["codon_changes"].append({
                    "position": i // 3,
                    "original_codon": orig_codon,
                    "optimized_codon": opt_codon,
                    "original_aa": orig_aa,
                    "optimized_aa": opt_aa,
                    "nucleotide_changes": codon_nt_changes,
                    "silent": orig_aa == opt_aa
                })
            except Exception as exc:
                analysis.setdefault("skipped_codons", []).append(
                    {"position": i // 3, "codon": orig_codon, "error": str(exc)}
                )

    if analysis.get("skipped_codons"):
        print(f"Warning: {len(analysis['skipped_codons'])} codon(s) could not be analysed")

    return analysis

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def _reverse_complement(sequence: str) -> str:
    """Reverse complement of a DNA sequence."""
    return sequence.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def _coding_view(sequence: str, location) -> str:
    """The sequence the optimiser actually acts on for a given location.

    No location -> the whole plus strand.  (start, end, strand) -> that region,
    reverse-complemented when strand == -1.  Validation and reporting must use
    the same view, otherwise a minus-strand optimisation is checked against the
    (unrelated) plus strand.
    """
    if not location:
        return sequence
    start, end, strand = location
    region = sequence[start:end]
    if strand == -1:
        region = _reverse_complement(region)
    return region


def _looks_like_dna(text: str) -> bool:
    """Return True if the string is a raw nucleotide sequence (any length).

    Used so short sequences (<= 10 nt) are not mistaken for file paths.
    """
    cleaned = "".join(str(text).split()).upper()
    if not cleaned:
        return False
    if "/" in str(text) or "\\" in str(text):
        return False
    return set(cleaned) <= set("ATCGUNRYSWKMBDHV")


def _path_exists(path) -> bool:
    """True only if ``path`` exists, without raising on an over-long name.

    A DNA sequence string is not a filesystem path: on Linux a single name
    longer than 255 bytes makes ``Path.exists()`` raise ``OSError``
    (ENAMETOOLONG) instead of returning False, which must fall through to the
    sequence branch instead of crashing the tool.
    """
    try:
        return path.exists()
    except (OSError, ValueError):
        return False


def run_codon_optimization(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    species: Optional[str] = None,
    location: Optional[Tuple[int, int, int]] = None,
    protein_length: Optional[int] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Optimize codon usage for specific host organisms while maintaining protein sequence.

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        species: Target species for codon optimization
        location: Location tuple (start, end, strand) for partial optimization
        protein_length: Length for random protein generation (if no input)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Codon-optimized DNA sequence
            - output_file: Path to output file (if saved)
            - metadata: Optimization metadata
            - statistics: Optimization statistics

    Example:
        >>> result = run_codon_optimization("input.fasta", species="e_coli")
        >>> print(f"Changed {result['statistics']['changed_codons']} codons")
    """
    # Setup
    input_path = Path(input_file) if isinstance(input_file, (str, Path)) else None
    if isinstance(input_file, str) and not input_file.strip():
        raise ValueError(
            "Input is empty: provide a FASTA file path or a DNA sequence string"
        )

    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}
    # Validate merged config values (CLI and --config go through here)
    _fmt = config.get("output_format")
    if _fmt is not None and str(_fmt).lower() != "fasta":
        raise ValueError(
            f"Config key 'output_format' must be 'fasta' (only FASTA output is "
            f"implemented; got {_fmt!r})"
        )
    for _key in ['default_protein_length']:
        _val = config.get(_key)
        if _val is not None and (isinstance(_val, bool) or not isinstance(_val, (int, float))):
            raise ValueError(f"Config key '{_key}' must be a number (got {type(_val).__name__})")
    if config.get("available_species") is not None and not isinstance(config["available_species"], list):
        raise ValueError(f"Config key 'available_species' must be a list (got {type(config['available_species']).__name__})")
    if config.get("species") is not None and not isinstance(config["species"], str):
        raise ValueError(f"Config key 'species' must be a string (got {type(config['species']).__name__})")
    if config.get("default_protein_length") is not None and config["default_protein_length"] < 1:
        raise ValueError(f"Random protein length must be >= 1 (got {config['default_protein_length']})")


    # Override config with direct parameters
    if species is not None:
        config["species"] = species
    if protein_length is not None:
        config["default_protein_length"] = protein_length

    # Validate species
    if config["species"] not in config["available_species"]:
        raise ValueError(f"Species '{config['species']}' not available. Choose from: {config['available_species']}")

    # Load input sequence
    if input_path and _path_exists(input_path):
        sequence = load_fasta(input_path)
        input_source = str(input_path)
    elif isinstance(input_file, str) and _looks_like_dna(input_file):
        sequence = input_file.upper().replace(' ', '').replace('\n', '')
        ambiguous = sorted(set(sequence) - set("ATCG"))
        if ambiguous:
            raise ValueError(
                f"Input sequence contains unsupported characters {ambiguous}; "
                "only A, T, G, C are supported (ambiguous IUPAC codes such as N "
                "are not)."
            )
        input_source = "direct_sequence"
    elif input_file:
        # A path/sequence WAS given but cannot be resolved - do not silently
        # substitute a random sequence for it.
        text = str(input_file)
        if any(sep in text for sep in ("/", "\\")) or Path(text).suffix:
            raise FileNotFoundError(f"Input file not found: {input_file}")
        raise ValueError(
            "Input is neither an existing file nor a DNA sequence "
            f"(only A, T, G, C are supported): {input_file!r}"
        )
    else:
        # No input given -> generate a random protein and reverse translate
        protein = random_protein_sequence(config["default_protein_length"], seed=42)
        sequence = reverse_translate(protein)
        input_source = f"generated_protein_{config['default_protein_length']}aa"

    if not sequence:
        raise ValueError("Input DNA sequence is empty")

    # Validate an explicit location before building the problem
    if location:
        _start, _end, _strand = location
        if _start < 0:
            raise ValueError(f"Invalid location {location}: start must be >= 0")
        if _end <= _start:
            raise ValueError(f"Invalid location {location}: end must be greater than start")
        if _end > len(sequence):
            raise ValueError(
                f"Invalid location {location}: end ({_end}) is beyond the sequence length ({len(sequence)})"
            )

    # Validate the sequence the optimisation will actually act on
    initial_view = _coding_view(sequence, location)
    validation = validate_coding_sequence(initial_view)
    if not validation["can_translate"]:
        raise ValueError(f"Input sequence cannot be properly translated: {validation['warnings']}")

    if validation["has_internal_stops"] and config["verify_translation"]:
        print(f"Warning: Found {validation['internal_stop_count']} internal stop codons")

    # Create optimization problem
    constraints = [
        EnforceTranslation(location=location)  # Maintain protein sequence
    ]

    objectives = [
        CodonOptimize(species=config["species"], location=location)  # Optimize codon usage
    ]

    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        objectives=objectives
    )

    # Solve optimization problem
    # First resolve constraints
    problem.resolve_constraints()

    # Then optimize objectives
    problem.optimize()

    # Get results
    final_sequence = problem.sequence

    # Verify constraints and objectives
    final_constraint_evals = problem.constraints_evaluations()

    constraint_violations = [c for c in final_constraint_evals if not c.passes]

    # Analyze optimization results
    final_view = _coding_view(final_sequence, location)
    codon_analysis = analyze_codon_changes(initial_view, final_view)

    # Verify protein sequence is maintained (if possible)
    protein_maintained = False
    final_protein = None
    if validation["can_translate"]:
        try:
            initial_protein = validation["protein_sequence"]
            final_protein = translate(final_view)
            protein_maintained = initial_protein == final_protein
        except Exception as exc:
            # protein_maintained stays False (fail-closed), but say so.
            print(f"Warning: could not verify protein preservation: {exc}")

    statistics = {
        "sequence_length": len(sequence),
        "species": config["species"],
        "location": location,
        "initial_validation": validation,
        "protein_maintained": protein_maintained,
        "constraint_violations": len(constraint_violations),
        "optimization_successful": len(constraint_violations) == 0 and protein_maintained,
        **codon_analysis
    }

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        header = f"codon_optimized_{config['species']}_changed_{codon_analysis.get('changed_codons', 0)}_codons"
        save_fasta(final_sequence, output_path, header)

    return {
        "result": final_sequence,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_source": input_source,
            "species": config["species"],
            "location": location,
            "config": config,
            "tool": "codon_optimization"
        },
        "statistics": statistics
    }

# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--input', '-i',
                       help='Input FASTA file with coding sequence (if not provided, generates random)')
    parser.add_argument('--output', '-o',
                       help='Output FASTA file path')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--species', '-s',
                       choices=DEFAULT_CONFIG["available_species"],
                       default=None,
                       help='Target species for codon optimization (default: e_coli)')
    parser.add_argument('--start', type=int,
                       help='Start position for partial optimization (0-based)')
    parser.add_argument('--end', type=int,
                       help='End position for partial optimization (0-based)')
    parser.add_argument('--strand', type=int, choices=[1, -1], default=None,
                       help='Strand for optimization (1 or -1, default: 1)')
    parser.add_argument('--length', '-l', type=int,
                       default=None,
                       help='Length of random protein to generate (if no input file)')
    parser.add_argument('--list-species', action='store_true',
                       help='List available species and exit')

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

            sys.exit(1)

    # List species option
    if args.list_species:
        print("Available species for codon optimization:")
        for species in DEFAULT_CONFIG["available_species"]:
            print(f"  - {species}")
        return

    # Determine location for optimization
    # A partial region spec must not be silently ignored (BUG-BY): require
    # both --start and --end, and reject a lone --strand.
    if (args.start is None) != (args.end is None):
        print("Error: --start and --end must be provided together")
        sys.exit(1)
    if args.strand is not None and args.start is None:
        print("Error: --strand requires --start and --end")
        sys.exit(1)

    location = None
    if args.start is not None and args.end is not None:
        location = (args.start, args.end, args.strand if args.strand is not None else 1)

    # Load config if provided
    config = None
    if args.config:
        try:
            with open(args.config) as f:
                config = json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: Config file not found: {args.config}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"❌ Error: Invalid JSON in config file: {e}")
            sys.exit(1)
        if not isinstance(config, dict):
            print(f"❌ Error: Config file must contain a JSON object: {args.config}")
            sys.exit(1)

    # Run optimization
    try:
        result = run_codon_optimization(
            input_file=args.input,
            output_file=args.output,
            config=config,
            species=args.species,
            location=location,
            protein_length=args.length
        )

        # Print results
        stats = result['statistics']
        print("\n" + "="*50)
        print("CODON OPTIMIZATION RESULTS")
        print("="*50)
        print(f"Target species: {stats['species']}")
        print(f"Sequence length: {stats['sequence_length']} bp")
        print(f"Total codons: {stats['total_codons']}")
        print(f"Changed codons: {stats['changed_codons']} ({100*stats['changed_codons']/stats['total_codons']:.1f}%)")
        print(f"Nucleotide changes: {stats['nucleotide_changes']} ({100*stats['nucleotide_changes']/stats['sequence_length']:.1f}%)")
        print(f"Amino acid changes: {stats.get('amino_acid_changes', 0)}")
        print(f"Protein sequence maintained: {stats['protein_maintained']}")
        print(f"Optimization successful: {stats['optimization_successful']}")

        if stats.get('initial_validation', {}).get('warnings'):
            print("\nWarnings:")
            for warning in stats['initial_validation']['warnings']:
                print(f"  - {warning}")

        # Show example codon changes
        if stats.get('codon_changes') and len(stats['codon_changes']) > 0:
            print("\nExample codon changes (first 5):")
            for change in stats['codon_changes'][:5]:
                silent_marker = " (silent)" if change['silent'] else " (non-silent!)"
                print(f"  Position {change['position']}: {change['original_codon']} -> {change['optimized_codon']} " +
                      f"({change['original_aa']} -> {change['optimized_aa']}){silent_marker}")

        if not stats['optimization_successful']:
            print("\n❌ Optimization did not satisfy all constraints - see details above")
            sys.exit(1)

        if result['output_file']:
            print(f"\n✅ Optimized sequence saved to: {result['output_file']}")
        else:
            print("\n✅ Optimization completed successfully")

        return result

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()