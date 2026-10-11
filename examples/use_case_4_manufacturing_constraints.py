#!/usr/bin/env python3
"""
Use Case 4: DNA Manufacturing Constraints

This script demonstrates how to optimize DNA sequences to meet common DNA synthesis
provider constraints, including restriction sites, homopolymers, GC content,
and other manufacturing limitations.

Usage:
    python use_case_4_manufacturing_constraints.py [--input INPUT_FILE] [--output OUTPUT_FILE] [--provider PROVIDER]
"""

import argparse
import os
import sys
from dnachisel import (
    DnaOptimizationProblem,
    AvoidPattern,
    EnforceGCContent,
    HomopolymerPattern,
    random_dna_sequence
)


def apply_manufacturing_constraints(sequence, provider="gen9", output_file=None):
    """
    Apply DNA manufacturing constraints based on provider specifications.

    Args:
        sequence (str): Input DNA sequence
        provider (str): DNA synthesis provider ("gen9", "idtdna", "twist", "genscript")
        output_file (str): Output file path for the optimized sequence

    Returns:
        str: Optimized sequence meeting manufacturing constraints
    """
    print("=" * 60)
    print("DNA CHISEL: Manufacturing Constraints Optimization")
    print("=" * 60)

    print(f"Provider: {provider.upper()}")
    print(f"Input sequence length: {len(sequence)} bp")

    # Define constraints based on common provider specifications
    if provider.lower() == "gen9":
        print("\nApplying Gen9 constraints:")
        print("- No BsaI or AarI restriction sites")
        print("- No homopolymers: 9+ A/T, 6+ G/C")
        print("- GC content: 40-65% global, 25-80% in 100bp windows")

        constraints = [
            # Restriction sites
            AvoidPattern("BsaI_site"),
            AvoidPattern("AarI_site"),
            # Homopolymers
            AvoidPattern(HomopolymerPattern("A", 9)),
            AvoidPattern(HomopolymerPattern("T", 9)),
            AvoidPattern(HomopolymerPattern("G", 6)),
            AvoidPattern(HomopolymerPattern("C", 6)),
            # GC content
            EnforceGCContent(0.40, 0.65),  # Global
            EnforceGCContent(0.25, 0.80, window=100),  # Local windows
        ]

    elif provider.lower() == "idtdna":
        print("\nApplying IDT DNA constraints:")
        print("- No BsaI, BsmBI, or BbsI restriction sites")
        print("- No homopolymers: 6+ any nucleotide")
        print("- GC content: 25-75% global, 15-85% in 50bp windows")

        constraints = [
            # Restriction sites
            AvoidPattern("BsaI_site"),
            AvoidPattern("BsmBI_site"),
            AvoidPattern("BbsI_site"),
            # Homopolymers
            AvoidPattern(HomopolymerPattern("A", 6)),
            AvoidPattern(HomopolymerPattern("T", 6)),
            AvoidPattern(HomopolymerPattern("G", 6)),
            AvoidPattern(HomopolymerPattern("C", 6)),
            # GC content
            EnforceGCContent(0.25, 0.75),  # Global
            EnforceGCContent(0.15, 0.85, window=50),  # Local windows
        ]

    elif provider.lower() == "twist":
        print("\nApplying Twist Bioscience constraints:")
        print("- No Type IIS restriction sites (BsaI, BsmBI, BbsI, BtgZI)")
        print("- No homopolymers: 8+ A/T, 5+ G/C")
        print("- GC content: 30-70% global, 20-80% in 75bp windows")

        constraints = [
            # Restriction sites (Type IIS enzymes)
            AvoidPattern("BsaI_site"),
            AvoidPattern("BsmBI_site"),
            AvoidPattern("BbsI_site"),
            AvoidPattern("BtgZI_site"),
            # Homopolymers
            AvoidPattern(HomopolymerPattern("A", 8)),
            AvoidPattern(HomopolymerPattern("T", 8)),
            AvoidPattern(HomopolymerPattern("G", 5)),
            AvoidPattern(HomopolymerPattern("C", 5)),
            # GC content
            EnforceGCContent(0.30, 0.70),  # Global
            EnforceGCContent(0.20, 0.80, window=75),  # Local windows
        ]

    elif provider.lower() == "genscript":
        print("\nApplying GenScript constraints:")
        print("- No BsaI, BsmBI, BbsI restriction sites")
        print("- No homopolymers: 6+ any nucleotide")
        print("- GC content: 30-70% global, 20-80% in 50bp windows")

        constraints = [
            # Restriction sites
            AvoidPattern("BsaI_site"),
            AvoidPattern("BsmBI_site"),
            AvoidPattern("BbsI_site"),
            # Homopolymers
            AvoidPattern(HomopolymerPattern("A", 6)),
            AvoidPattern(HomopolymerPattern("T", 6)),
            AvoidPattern(HomopolymerPattern("G", 6)),
            AvoidPattern(HomopolymerPattern("C", 6)),
            # GC content
            EnforceGCContent(0.30, 0.70),  # Global
            EnforceGCContent(0.20, 0.80, window=50),  # Local windows
        ]

    else:
        print(f"Error: Unknown provider '{provider}'")
        print("Available providers: gen9, idtdna, twist, genscript")
        sys.exit(1)

    # Create optimization problem
    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        logger=None
    )

    print(f"\nTotal constraints: {len(constraints)}")
    print("\nChecking initial constraint violations...")
    initial_summary = problem.constraints_text_summary()
    print(initial_summary)

    # Count initial violations
    initial_violations = len([c for c in problem.constraints_evaluations() if not c.passes])

    print(f"\nResolving {initial_violations} constraint violations...")
    problem.resolve_constraints()

    print("\nFinal constraint check:")
    final_summary = problem.constraints_text_summary()
    print(final_summary)

    final_sequence = problem.sequence

    # Final statistics
    changes = sum(1 for a, b in zip(sequence, final_sequence) if a != b)
    print("\nOptimization Statistics:")
    print(f"Initial violations: {initial_violations}")
    print(f"Nucleotide changes: {changes} / {len(sequence)} ({100*changes/len(sequence):.1f}%)")
    print(f"All constraints satisfied: {all(c.passes for c in problem.constraints_evaluations())}")

    if output_file:
        out_dir = os.path.dirname(output_file)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(output_file, 'w') as f:
            f.write(f">{provider.upper()}_compliant_sequence\n")
            f.write(final_sequence)
        print(f"\nOptimized sequence saved to: {output_file}")

    print("\nOptimization complete!")
    print(f"Final sequence length: {len(final_sequence)} bp")

    return final_sequence


def main():
    parser = argparse.ArgumentParser(
        description="Optimize DNA sequences for manufacturing constraints"
    )
    parser.add_argument(
        "--input", "-i",
        default=None,
        help="Input DNA sequence file (FASTA format). If not provided, uses random sequence."
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output file for optimized sequence (default: <provider>_optimized.fasta)"
    )
    parser.add_argument(
        "--provider", "-p",
        default="gen9",
        choices=["gen9", "idtdna", "twist", "genscript"],
        help="DNA synthesis provider constraints to apply"
    )
    parser.add_argument(
        "--length", "-l",
        type=int,
        default=4000,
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

    # Set default output file if not provided
    if args.output is None:
        args.output = f"results/{args.provider}_optimized.fasta"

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
        optimized_sequence = apply_manufacturing_constraints(
            sequence=sequence,
            provider=args.provider,
            output_file=args.output
        )

        print("\nExample of optimized sequence (first 100 bp):")
        print(optimized_sequence[:100])

        print(f"\n{args.provider.upper()} manufacturing constraints successfully applied!")
        print("The sequence is now suitable for DNA synthesis.")

    except Exception as e:
        print(f"Error during optimization: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()