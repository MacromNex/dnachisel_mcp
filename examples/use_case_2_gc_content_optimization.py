#!/usr/bin/env python3
"""
Use Case 2: GC Content Optimization

This script demonstrates how to optimize GC content in DNA sequences to meet
manufacturing constraints and improve sequence stability. Typical constraints
include global GC content and sliding window GC content limits.

Usage:
    python use_case_2_gc_content_optimization.py [--input INPUT_FILE] [--output OUTPUT_FILE] [--gc-min MIN] [--gc-max MAX]
"""

import argparse
import os
import sys
from dnachisel import (
    DnaOptimizationProblem,
    EnforceGCContent,
    random_dna_sequence
)
from dnachisel.biotools import gc_content


def optimize_gc_content(sequence, gc_min=0.4, gc_max=0.6, window_size=50,
                       window_gc_min=0.25, window_gc_max=0.8, output_file=None):
    """
    Optimize GC content in a DNA sequence.

    Args:
        sequence (str): Input DNA sequence
        gc_min (float): Minimum global GC content (0.0-1.0)
        gc_max (float): Maximum global GC content (0.0-1.0)
        window_size (int): Sliding window size for local GC content
        window_gc_min (float): Minimum window GC content (0.0-1.0)
        window_gc_max (float): Maximum window GC content (0.0-1.0)
        output_file (str): Output file path for the optimized sequence

    Returns:
        str: Optimized sequence with corrected GC content
    """
    print("=" * 50)
    print("DNA CHISEL: GC Content Optimization")
    print("=" * 50)

    print(f"Target global GC content: {gc_min:.1%} - {gc_max:.1%}")
    print(f"Target window GC content: {window_gc_min:.1%} - {window_gc_max:.1%} (window size: {window_size} bp)")

    # Calculate initial GC content
    initial_gc = gc_content(sequence)
    print(f"\nInput sequence length: {len(sequence)} bp")
    print(f"Initial global GC content: {initial_gc:.1%}")

    # Create GC content constraints
    constraints = [
        # Global GC content constraint
        EnforceGCContent(mini=gc_min, maxi=gc_max),
        # Sliding window GC content constraint
        EnforceGCContent(mini=window_gc_min, maxi=window_gc_max, window=window_size),
    ]

    # Create optimization problem
    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        logger=None
    )

    print("\nChecking initial constraints...")
    initial_summary = problem.constraints_text_summary()
    print(initial_summary)

    print("\nResolving GC content constraints...")
    problem.resolve_constraints()

    print("\nFinal constraint check:")
    final_summary = problem.constraints_text_summary()
    print(final_summary)

    final_sequence = problem.sequence

    # Calculate final GC content
    final_gc = gc_content(final_sequence)
    print("\nOptimization Results:")
    print(f"Initial GC content: {initial_gc:.1%}")
    print(f"Final GC content: {final_gc:.1%}")
    print(f"GC content change: {final_gc - initial_gc:+.1%}")

    # Analyze sliding window GC content
    print(f"\nSliding window analysis (window size: {window_size} bp):")
    window_gcs = []
    for i in range(0, len(final_sequence) - window_size + 1, window_size):
        window_seq = final_sequence[i:i + window_size]
        window_gc = gc_content(window_seq)
        window_gcs.append(window_gc)

    if window_gcs:
        print(f"Window GC content range: {min(window_gcs):.1%} - {max(window_gcs):.1%}")
        print(f"Average window GC content: {sum(window_gcs)/len(window_gcs):.1%}")

    if output_file:
        out_dir = os.path.dirname(output_file)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(output_file, 'w') as f:
            f.write(f">GC_optimized_sequence_global_{final_gc:.1%}\n")
            f.write(final_sequence)
        print(f"\nOptimized sequence saved to: {output_file}")

    print("\nOptimization complete!")
    print(f"Final sequence length: {len(final_sequence)} bp")
    print(f"Sequence changed: {sequence != final_sequence}")

    return final_sequence


def main():
    parser = argparse.ArgumentParser(
        description="Optimize GC content in DNA sequences"
    )
    parser.add_argument(
        "--input", "-i",
        default=None,
        help="Input DNA sequence file (FASTA format). If not provided, uses random sequence."
    )
    parser.add_argument(
        "--output", "-o",
        default="results/gc_optimized_sequence.fasta",
        help="Output file for optimized sequence"
    )
    parser.add_argument(
        "--gc-min",
        type=float,
        default=0.4,
        help="Minimum global GC content (0.0-1.0, default: 0.4)"
    )
    parser.add_argument(
        "--gc-max",
        type=float,
        default=0.6,
        help="Maximum global GC content (0.0-1.0, default: 0.6)"
    )
    parser.add_argument(
        "--window-size",
        type=int,
        default=50,
        help="Sliding window size for local GC content analysis (default: 50)"
    )
    parser.add_argument(
        "--window-gc-min",
        type=float,
        default=0.25,
        help="Minimum window GC content (0.0-1.0, default: 0.25)"
    )
    parser.add_argument(
        "--window-gc-max",
        type=float,
        default=0.8,
        help="Maximum window GC content (0.0-1.0, default: 0.8)"
    )
    parser.add_argument(
        "--length", "-l",
        type=int,
        default=3000,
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

    # Validate GC content ranges
    if not (0 <= args.gc_min <= 1 and 0 <= args.gc_max <= 1 and args.gc_min <= args.gc_max):
        print("Error: Invalid global GC content range. Must be 0 <= gc_min <= gc_max <= 1")
        sys.exit(1)

    if not (0 <= args.window_gc_min <= 1 and 0 <= args.window_gc_max <= 1 and args.window_gc_min <= args.window_gc_max):
        print("Error: Invalid window GC content range. Must be 0 <= window_gc_min <= window_gc_max <= 1")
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
        # Generate a GC-extreme sequence (well outside the 40-60% target) so
        # the default run actually exercises GC optimisation instead of being
        # a no-op.
        sequence = random_dna_sequence(args.length, gc_share=0.7, seed=42)
        print(f"Generated GC-rich random sequence of {args.length} bp")

    # Run optimization
    try:
        optimized_sequence = optimize_gc_content(
            sequence=sequence,
            gc_min=args.gc_min,
            gc_max=args.gc_max,
            window_size=args.window_size,
            window_gc_min=args.window_gc_min,
            window_gc_max=args.window_gc_max,
            output_file=args.output
        )

        print("\nExample of optimized sequence (first 100 bp):")
        print(optimized_sequence[:100])

    except Exception as e:
        print(f"Error during optimization: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()