#!/usr/bin/env python3
"""
Use Case 3: Codon Optimization

This script demonstrates how to optimize codon usage for specific host organisms
while maintaining the protein sequence. This is essential for gene expression
optimization in heterologous systems.

Usage:
    python use_case_3_codon_optimization.py [--input INPUT_FILE] [--output OUTPUT_FILE] [--species SPECIES]
"""

import argparse
import os
import sys
from dnachisel import (
    DnaOptimizationProblem,
    CodonOptimize,
    EnforceTranslation,
    random_protein_sequence,
    reverse_translate,
    translate
)


def reverse_complement(sequence: str) -> str:
    """Reverse complement of a DNA sequence."""
    return sequence.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def coding_view(sequence: str, location) -> str:
    """The strand the optimisation acts on for a given location."""
    if not location:
        return sequence
    start, end, strand = location
    region = sequence[start:end]
    return reverse_complement(region) if strand == -1 else region


def optimize_codons(sequence, species="e_coli", location=None, output_file=None):
    """
    Optimize codon usage for a specific host organism.

    Args:
        sequence (str): Input DNA sequence (should be coding sequence)
        species (str): Target species for codon optimization
        location (tuple): Location tuple (start, end, strand) for partial optimization
        output_file (str): Output file path for the optimized sequence

    Returns:
        str: Codon-optimized sequence
    """
    if location:
        _start, _end, _strand = location
        if _start < 0:
            print(f"Error: start ({_start}) must be >= 0")
            sys.exit(1)
        if _end <= _start:
            print(f"Error: end ({_end}) must be greater than start ({_start})")
            sys.exit(1)
        if _end > len(sequence):
            print(f"Error: End position ({_end}) is beyond sequence length ({len(sequence)})")
            sys.exit(1)

    print("=" * 50)
    print("DNA CHISEL: Codon Optimization")
    print("=" * 50)

    print(f"Target organism: {species}")
    print(f"Input sequence length: {len(sequence)} bp")

    # Check if sequence is divisible by 3 (proper coding sequence)
    if len(sequence) % 3 != 0:
        print("Warning: Sequence length is not divisible by 3. This may not be a proper coding sequence.")

    # Translate initial sequence to check for stop codons
    try:
        view = coding_view(sequence, location)
        initial_protein = translate(view)
        print(f"Initial protein length: {len(initial_protein)} amino acids")

        # Check for internal stop codons
        internal_stops = initial_protein[:-1].count('*')
        if internal_stops > 0:
            print(f"Warning: Found {internal_stops} internal stop codon(s) in the sequence.")
        else:
            print("No internal stop codons found - good!")

    except Exception as e:
        print(f"Warning: Could not translate sequence: {e}")
        initial_protein = None

    # Create optimization problem
    constraints = [
        EnforceTranslation(location=location)  # Maintain protein sequence
    ]

    objectives = [
        CodonOptimize(species=species, location=location)  # Optimize codon usage
    ]

    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        objectives=objectives
    )

    print("\nChecking initial constraints and objectives...")
    print("Constraints:")
    print(problem.constraints_text_summary())
    print("Objectives:")
    print(problem.objectives_text_summary())

    print("\nResolving constraints (ensuring translation is maintained)...")
    problem.resolve_constraints()

    print("Constraints after resolution:")
    print(problem.constraints_text_summary())

    print("\nOptimizing codon usage...")
    problem.optimize()

    print("\nFinal results:")
    print("Constraints:")
    print(problem.constraints_text_summary())
    print("Objectives:")
    print(problem.objectives_text_summary())

    final_sequence = problem.sequence

    # Verify protein sequence is maintained
    if initial_protein:
        try:
            final_protein = translate(coding_view(final_sequence, location))
            if initial_protein == final_protein:
                print("✓ Protein sequence successfully maintained!")
            else:
                print("✗ Warning: Protein sequence changed during optimization!")
                print(f"Initial: {initial_protein[:50]}...")
                print(f"Final:   {final_protein[:50]}...")
        except Exception as e:
            print(f"Warning: Could not verify final protein: {e}")

    # Calculate codon usage statistics
    changes = sum(1 for i, (a, b) in enumerate(zip(sequence, final_sequence)) if a != b)
    print("\nOptimization Statistics:")
    print(f"Nucleotide changes: {changes} / {len(sequence)} ({100*changes/len(sequence):.1f}%)")
    print(f"Codons potentially optimized: {changes//3}")

    if output_file:
        out_dir = os.path.dirname(output_file)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(output_file, 'w') as f:
            f.write(f">Codon_optimized_for_{species}\n")
            f.write(final_sequence)
        print(f"\nOptimized sequence saved to: {output_file}")

    print("\nOptimization complete!")
    print(f"Final sequence length: {len(final_sequence)} bp")

    return final_sequence


def main():
    parser = argparse.ArgumentParser(
        description="Optimize codon usage for specific host organisms"
    )
    parser.add_argument(
        "--input", "-i",
        default=None,
        help="Input DNA sequence file (FASTA format). Should be a coding sequence."
    )
    parser.add_argument(
        "--output", "-o",
        default="results/codon_optimized_sequence.fasta",
        help="Output file for optimized sequence"
    )
    parser.add_argument(
        "--species", "-s",
        default="e_coli",
        choices=["e_coli", "s_cerevisiae", "b_subtilis", "h_sapiens", "c_elegans", "d_melanogaster"],
        help="Target species for codon optimization"
    )
    parser.add_argument(
        "--start",
        type=int,
        help="Start position for partial optimization (0-based)"
    )
    parser.add_argument(
        "--end",
        type=int,
        help="End position for partial optimization (0-based)"
    )
    parser.add_argument(
        "--strand",
        type=int,
        choices=[1, -1],
        default=None,
        help="Strand for optimization (1 or -1, default: 1)"
    )
    parser.add_argument(
        "--length", "-l",
        type=int,
        default=1200,
        help="Length of random protein to generate and reverse translate (if no input file provided)"
    )

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

            sys.exit(1)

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
        strand = args.strand if args.strand is not None else 1
        location = (args.start, args.end, strand)
        print(f"Optimizing region {args.start}-{args.end} on strand {strand}")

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
        # Generate a random protein and reverse translate to get a coding sequence
        protein = random_protein_sequence(args.length, seed=42)
        sequence = reverse_translate(protein)
        print(f"Generated random protein of {args.length} amino acids")
        print(f"Reverse translated to {len(sequence)} bp DNA sequence")

    # Validate sequence length
    if location:
        if args.end > len(sequence):
            print(f"Error: End position ({args.end}) is beyond sequence length ({len(sequence)})")
            sys.exit(1)

    # Run optimization
    try:
        optimized_sequence = optimize_codons(
            sequence=sequence,
            species=args.species,
            location=location,
            output_file=args.output
        )

        print("\nExample of optimized sequence (first 150 bp):")
        print(optimized_sequence[:150])

        # Show codon changes
        print("\nExample of codon changes (first 5 codons):")
        # Read the strand that was actually optimised (honours --strand).
        original_view = coding_view(sequence, location)
        optimized_view = coding_view(optimized_sequence, location)
        for i in range(0, min(15, len(original_view)), 3):
            original_codon = original_view[i:i+3]
            optimized_codon = optimized_view[i:i+3]
            if len(original_codon) == 3 and len(optimized_codon) == 3:
                aa = translate(original_codon) if len(original_codon) == 3 else "?"
                change_marker = " -> " if original_codon != optimized_codon else " == "
                print(f"  {original_codon}{change_marker}{optimized_codon} ({aa})")

    except Exception as e:
        print(f"Error during optimization: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()