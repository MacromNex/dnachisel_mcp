#!/usr/bin/env python3
"""
Use Case 5: Comprehensive DNA Optimization

This script demonstrates a complete DNA optimization workflow combining multiple
constraints and objectives: codon optimization, restriction site removal,
GC content optimization, and manufacturing constraints.

Usage:
    python use_case_5_comprehensive_optimization.py [--input INPUT_FILE] [--output OUTPUT_FILE] [--species SPECIES]
"""

import argparse
import os
import sys
from dnachisel import (
    DnaOptimizationProblem,
    AvoidPattern,
    EnforceGCContent,
    EnforceTranslation,
    CodonOptimize,
    HomopolymerPattern,
    random_protein_sequence,
    reverse_translate,
    translate
)
from dnachisel.biotools import gc_content


def comprehensive_optimization(sequence, species="e_coli", coding_regions=None,
                             gc_target=0.5, output_file=None):
    """
    Perform comprehensive DNA optimization with multiple constraints and objectives.

    Args:
        sequence (str): Input DNA sequence
        species (str): Target species for codon optimization
        coding_regions (list): List of (start, end, strand) tuples for coding regions
        gc_target (float): Target GC content (0.0-1.0)
        output_file (str): Output file path for the optimized sequence

    Returns:
        str: Fully optimized sequence
    """
    print("=" * 60)
    print("DNA CHISEL: Comprehensive Optimization")
    print("=" * 60)

    print(f"Input sequence length: {len(sequence)} bp")
    print(f"Target organism: {species}")
    print(f"Target GC content: {gc_target:.1%}")

    # Calculate initial metrics
    initial_gc = gc_content(sequence)
    print(f"Initial GC content: {initial_gc:.1%}")

    if coding_regions:
        # Fail fast with a clear message instead of an internal DnaChisel error.
        for start, end, strand in coding_regions:
            if start < 0:
                print(f"Error: region start ({start}) must be >= 0")
                sys.exit(1)
            if end <= start:
                print(f"Error: region end ({end}) must be greater than its start ({start})")
                sys.exit(1)
            if end > len(sequence):
                print(f"Error: region end ({end}) is beyond the sequence length ({len(sequence)})")
                sys.exit(1)
            if (end - start) % 3 != 0:
                print(f"Error: region {start}-{end} length ({end - start}) must be a multiple of 3")
                sys.exit(1)
        print(f"Coding regions to optimize: {len(coding_regions)}")
        for i, (start, end, strand) in enumerate(coding_regions):
            print(f"  Region {i+1}: {start}-{end} (strand {strand})")
    else:
        # Assume entire sequence is coding if not specified
        if len(sequence) % 3 == 0:
            coding_regions = [(0, len(sequence), 1)]
            print("Treating entire sequence as single coding region")
        else:
            print("Sequence length not divisible by 3 - no codon optimization will be performed")
            coding_regions = []

    # PHASE 1: DEFINE CONSTRAINTS (must be satisfied)
    print("\n" + "="*40)
    print("PHASE 1: Defining Constraints")
    print("="*40)

    constraints = []

    # 1. Manufacturing constraints (DNA synthesis requirements)
    manufacturing_constraints = [
        AvoidPattern("BsaI_site"),
        AvoidPattern("BsmBI_site"),
        AvoidPattern("AarI_site"),
        AvoidPattern(HomopolymerPattern("A", 8)),
        AvoidPattern(HomopolymerPattern("T", 8)),
        AvoidPattern(HomopolymerPattern("G", 6)),
        AvoidPattern(HomopolymerPattern("C", 6)),
        EnforceGCContent(0.25, 0.75),  # Global GC constraints
        EnforceGCContent(0.15, 0.85, window=50),  # Local GC constraints
    ]
    constraints.extend(manufacturing_constraints)
    print(f"Added {len(manufacturing_constraints)} manufacturing constraints")

    # 2. Translation constraints (maintain protein sequences)
    translation_constraints = []
    for start, end, strand in coding_regions:
        translation_constraints.append(EnforceTranslation(location=(start, end, strand)))
    constraints.extend(translation_constraints)
    print(f"Added {len(translation_constraints)} translation constraints")

    # PHASE 2: DEFINE OBJECTIVES (optimization targets)
    print("\n" + "="*40)
    print("PHASE 2: Defining Objectives")
    print("="*40)

    objectives = []

    # 1. Codon optimization for target species
    codon_objectives = []
    for start, end, strand in coding_regions:
        codon_objectives.append(CodonOptimize(species=species, location=(start, end, strand)))
    objectives.extend(codon_objectives)
    print(f"Added {len(codon_objectives)} codon optimization objectives")

    # 2. GC content optimization
    gc_objectives = [
        # target= makes this an optimisation TARGET (minimise |GC - target|).
        # A positional value would bind to 'mini' (= "GC >= target") and the
        # optimiser would drift up to the constraint ceiling instead.
        EnforceGCContent(target=gc_target, boost=1000)  # High boost for strong preference
    ]
    objectives.extend(gc_objectives)
    print(f"Added {len(gc_objectives)} GC content objectives (target: {gc_target:.1%})")

    # PHASE 3: CREATE AND SOLVE OPTIMIZATION PROBLEM
    print("\n" + "="*40)
    print("PHASE 3: Optimization")
    print("="*40)

    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        objectives=objectives,
        logger=None
    )

    print(f"Total constraints: {len(constraints)}")
    print(f"Total objectives: {len(objectives)}")

    # Check initial status
    print("\nInitial constraint violations:")
    initial_constraint_summary = problem.constraints_text_summary()
    print(initial_constraint_summary)

    print("\nInitial objective scores:")
    initial_objective_summary = problem.objectives_text_summary()
    print(initial_objective_summary)

    # Resolve constraints first
    print("\nStep 1: Resolving constraints...")
    problem.resolve_constraints()

    print("Constraints after resolution:")
    constraint_summary = problem.constraints_text_summary()
    print(constraint_summary)

    # Optimize objectives
    print("\nStep 2: Optimizing objectives...")
    problem.optimize()

    print("\nFinal results:")
    print("Constraints:")
    final_constraint_summary = problem.constraints_text_summary()
    print(final_constraint_summary)

    print("Objectives:")
    final_objective_summary = problem.objectives_text_summary()
    print(final_objective_summary)

    final_sequence = problem.sequence

    # PHASE 4: RESULTS ANALYSIS
    print("\n" + "="*40)
    print("PHASE 4: Results Analysis")
    print("="*40)

    # Overall statistics
    changes = sum(1 for a, b in zip(sequence, final_sequence) if a != b)
    final_gc = gc_content(final_sequence)

    print("Optimization Summary:")
    print(f"  Nucleotide changes: {changes} / {len(sequence)} ({100*changes/len(sequence):.1f}%)")
    print(f"  GC content change: {initial_gc:.1%} -> {final_gc:.1%} ({final_gc-initial_gc:+.1%})")
    print(f"  All constraints satisfied: {all(c.passes for c in problem.constraints_evaluations())}")

    # Verify protein sequences are maintained
    if coding_regions:
        print("\nProtein sequence verification:")
        for i, (start, end, strand) in enumerate(coding_regions):
            try:
                if strand == 1:
                    original_cds = sequence[start:end]
                    optimized_cds = final_sequence[start:end]
                else:
                    # Handle reverse strand
                    from dnachisel.biotools import reverse_complement
                    original_cds = reverse_complement(sequence[start:end])
                    optimized_cds = reverse_complement(final_sequence[start:end])

                original_protein = translate(original_cds)
                optimized_protein = translate(optimized_cds)

                if original_protein == optimized_protein:
                    print(f"  Region {i+1}: ✓ Protein sequence maintained")
                else:
                    print(f"  Region {i+1}: ✗ Protein sequence changed!")

                # Calculate codon changes
                codon_changes = sum(1 for j in range(0, len(original_cds), 3)
                                   if original_cds[j:j+3] != optimized_cds[j:j+3])
                total_codons = len(original_cds) // 3
                print(f"    Codon changes: {codon_changes} / {total_codons} ({100*codon_changes/total_codons:.1f}%)")

            except Exception as e:
                print(f"  Region {i+1}: Error verifying protein: {e}")

    if output_file:
        out_dir = os.path.dirname(output_file)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(output_file, 'w') as f:
            f.write(f">Comprehensively_optimized_for_{species}_GC_{final_gc:.1%}\n")
            f.write(final_sequence)
        print(f"\nOptimized sequence saved to: {output_file}")

    print("\nComprehensive optimization complete!")
    print("The sequence is now optimized for:")
    print(f"  - {species} expression")
    print("  - DNA synthesis manufacturing")
    print(f"  - Target GC content ({gc_target:.1%})")
    print("  - Restriction enzyme compatibility")

    return final_sequence


def main():
    parser = argparse.ArgumentParser(
        description="Comprehensive DNA optimization for multiple constraints and objectives"
    )
    parser.add_argument(
        "--input", "-i",
        default=None,
        help="Input DNA sequence file (FASTA format). Should contain coding sequence(s)."
    )
    parser.add_argument(
        "--output", "-o",
        default="results/comprehensive_optimized.fasta",
        help="Output file for optimized sequence"
    )
    parser.add_argument(
        "--species", "-s",
        default="e_coli",
        choices=["e_coli", "s_cerevisiae", "b_subtilis", "h_sapiens", "c_elegans", "d_melanogaster"],
        help="Target species for codon optimization"
    )
    parser.add_argument(
        "--gc-target",
        type=float,
        default=0.5,
        help="Target GC content (0.0-1.0, default: 0.5)"
    )
    parser.add_argument(
        "--coding-start",
        type=int,
        action="append",
        help="Start of a coding region (repeatable). GC/manufacturing constraints apply to the WHOLE sequence; only translation is enforced per region"
    )
    parser.add_argument(
        "--coding-end",
        type=int,
        action="append",
        help="End of a coding region (repeatable; must match the number of --coding-start)"
    )
    parser.add_argument(
        "--coding-strand",
        type=int,
        choices=[1, -1],
        action="append",
        help="Strand of coding region (1 or -1, can use multiple times)"
    )
    parser.add_argument(
        "--length", "-l",
        type=int,
        default=1500,
        help="Length of random protein to generate (if no input file provided)"
    )

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

            sys.exit(1)

    # Validate GC target
    if not (0 <= args.gc_target <= 1):
        print("Error: GC target must be between 0.0 and 1.0")
        sys.exit(1)

    # A partial region spec must not be silently ignored (BUG-BY).
    if bool(args.coding_start) != bool(args.coding_end):
        print("Error: --coding-start and --coding-end must be provided together")
        sys.exit(1)
    if args.coding_strand and not args.coding_start:
        print("Error: --coding-strand requires --coding-start and --coding-end")
        sys.exit(1)

    # Parse coding regions
    coding_regions = None
    if args.coding_start and args.coding_end:
        if len(args.coding_start) != len(args.coding_end):
            print("Error: Number of start positions must match number of end positions")
            sys.exit(1)

        strands = args.coding_strand or [1] * len(args.coding_start)
        if len(strands) == 1 and len(args.coding_start) > 1:
            strands = strands * len(args.coding_start)
        elif len(strands) != len(args.coding_start):
            print("Error: Number of strands must match number of coding regions or be 1")
            sys.exit(1)

        coding_regions = list(zip(args.coding_start, args.coding_end, strands))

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
        # Generate a random protein and reverse translate
        protein = random_protein_sequence(args.length, seed=42)
        sequence = reverse_translate(protein)
        print(f"Generated random protein of {args.length} amino acids")
        print(f"Reverse translated to {len(sequence)} bp DNA sequence")

    # Run comprehensive optimization
    try:
        optimized_sequence = comprehensive_optimization(
            sequence=sequence,
            species=args.species,
            coding_regions=coding_regions,
            gc_target=args.gc_target,
            output_file=args.output
        )

        print("\nExample of optimized sequence (first 150 bp):")
        print(optimized_sequence[:150])

    except Exception as e:
        print(f"Error during optimization: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()