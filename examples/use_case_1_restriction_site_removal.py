#!/usr/bin/env python3
"""
Use Case 1: Remove Restriction Sites from DNA Sequence

This script demonstrates how to remove restriction enzyme sites from a DNA sequence
while maintaining the sequence functionality. This is useful for DNA manufacturing
constraints and cloning requirements.

Usage:
    python use_case_1_restriction_site_removal.py [--input INPUT_FILE] [--output OUTPUT_FILE] [--enzyme ENZYME_NAME]
"""

import argparse
import os
import sys
from dnachisel import DnaOptimizationProblem, AvoidPattern, random_dna_sequence
from Bio.Restriction import AllEnzymes


def _validate_enzyme_names(enzyme_names):
    """Reject names that are not real Bio.Restriction enzymes.

    Without this a typo (e.g. "NotAZyme") silently creates a meaningless
    literal pattern, the optimizer changes nothing, and the script still
    reports success.
    """
    known = {enzyme.__name__ for enzyme in AllEnzymes}
    unknown = [name for name in enzyme_names if name not in known]
    if unknown:
        raise ValueError(
            "Unknown restriction enzyme(s): " + ", ".join(unknown)
            + ". Use a Bio.Restriction enzyme name (e.g. EcoRI, BsaI)."
        )
    return enzyme_names


def remove_restriction_sites(sequence, enzyme_names=None, output_file=None):
    """
    Remove restriction enzyme sites from a DNA sequence.

    Args:
        sequence (str): Input DNA sequence
        enzyme_names (list): List of enzyme names to avoid (default: the first
            ten 6 bp cutters, alphabetically - not all 6 bp enzymes)
        output_file (str): Output file path for the optimized sequence

    Returns:
        str: Optimized sequence without restriction sites
    """
    print("=" * 50)
    print("DNA CHISEL: Restriction Site Removal")
    print("=" * 50)

    if enzyme_names is None:
        # Default: the first ten 6 bp cutters (alphabetical). AllEnzymes is a
        # set, so iterating it directly would pick a different ten every run.
        enzyme_names = sorted(
            str(enzyme) for enzyme in AllEnzymes
            if hasattr(enzyme, 'size') and enzyme.size == 6
        )[:10]  # deterministic, limited to 10 for performance
        print(f"Targeting {len(enzyme_names)} 6 bp restriction enzymes (first ten alphabetically): {', '.join(enzyme_names[:5])}...")
    else:
        print(f"Targeting specific enzymes: {', '.join(enzyme_names)}")

    enzyme_names = _validate_enzyme_names(enzyme_names)

    # Create constraint for each enzyme site
    constraints = []
    for enzyme in enzyme_names:
        try:
            constraints.append(AvoidPattern(f"{enzyme}_site"))
        except Exception:
            # Try with just the enzyme name if _site doesn't work
            constraints.append(AvoidPattern(enzyme))

    print(f"Created {len(constraints)} constraints")

    # Create and resolve the optimization problem
    print(f"\nInput sequence length: {len(sequence)} bp")

    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        logger=None
    )

    print("\nChecking initial constraints...")
    initial_summary = problem.constraints_text_summary()
    print(initial_summary)

    print("\nResolving constraints (removing restriction sites)...")
    problem.resolve_constraints()

    print("\nFinal constraint check:")
    final_summary = problem.constraints_text_summary()
    print(final_summary)

    final_sequence = problem.sequence

    if output_file:
        out_dir = os.path.dirname(output_file)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(output_file, 'w') as f:
            f.write(">Optimized_sequence_no_restriction_sites\n")
            f.write(final_sequence)
        print(f"\nOptimized sequence saved to: {output_file}")

    print("\nOptimization complete!")
    print(f"Final sequence length: {len(final_sequence)} bp")
    print(f"Sequence changed: {sequence != final_sequence}")

    return final_sequence


def main():
    parser = argparse.ArgumentParser(
        description="Remove restriction enzyme sites from DNA sequences"
    )
    parser.add_argument(
        "--input", "-i",
        default=None,
        help="Input DNA sequence file (FASTA format). If not provided, uses random sequence."
    )
    parser.add_argument(
        "--output", "-o",
        default="results/optimized_no_restriction_sites.fasta",
        help="Output file for optimized sequence"
    )
    parser.add_argument(
        "--enzyme", "-e",
        action="append",
        help="Specific enzyme name to avoid (can use multiple times). If not specified, targets the first ten 6 bp cutters (alphabetically)."
    )
    parser.add_argument(
        "--length", "-l",
        type=int,
        default=5000,
        help="Length of random DNA sequence to generate (if no input file provided)"
    )

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

            sys.exit(1)

    # Get input sequence
    if args.input:
        try:
            with open(args.input, 'r') as f:
                content = f.read()
                # Simple FASTA parser
                if content.startswith('>'):
                    sequence = ''.join(content.split('\n')[1:]).replace(' ', '')
                else:
                    sequence = content.replace('\n', '').replace(' ', '')
            print(f"Loaded sequence from {args.input}")
        except FileNotFoundError:
            print(f"Error: Input file '{args.input}' not found.")
            sys.exit(1)
    else:
        sequence = random_dna_sequence(args.length, seed=42)
        print(f"Generated random sequence of {args.length} bp")

    # Run optimization
    try:
        optimized_sequence = remove_restriction_sites(
            sequence=sequence,
            enzyme_names=args.enzyme,
            output_file=args.output
        )
        print("\nExample of optimized sequence (first 100 bp):")
        print(optimized_sequence[:100])

    except Exception as e:
        print(f"Error during optimization: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()