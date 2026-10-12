#!/usr/bin/env python3
"""
Script: comprehensive_optimization.py
Description: Comprehensive DNA optimization combining multiple constraints and objectives

Original Use Case: examples/use_case_5_comprehensive_optimization.py
Dependencies Removed: Simplified reverse_complement import handling
Dependencies Minimized: Only essential dnachisel imports

Usage:
    python scripts/comprehensive_optimization.py --input <input_file> --output <output_file>

Example:
    python scripts/comprehensive_optimization.py --input examples/data/sample_gene.fasta --output results/comprehensive_optimized.fasta --species e_coli --gc-target 0.5
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
from pathlib import Path
from typing import Union, Optional, Dict, Any, List, Tuple
import json
import sys

# Essential DNAChisel imports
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

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "species": "e_coli",
    "available_species": [
        "e_coli", "s_cerevisiae", "b_subtilis",
        "h_sapiens", "c_elegans", "d_melanogaster"
    ],
    "gc_target": 0.5,
    "default_protein_length": 800,
    "optimization_phases": ["constraints", "objectives"],
    "output_format": "fasta",
}

# Manufacturing constraints (simplified from manufacturing script)
MANUFACTURING_CONSTRAINTS = {
    "restriction_sites": ["BsaI_site", "BsmBI_site", "AarI_site"],
    "homopolymers": {"A": 8, "T": 8, "G": 6, "C": 6},
    "gc_global": (0.25, 0.75),
    "gc_window": (0.15, 0.85, 50)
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

def save_fasta(sequence: str, file_path: Path, header: str = "comprehensive_optimized_sequence") -> None:
    """Save DNA sequence to FASTA file."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(f">{header}\n")
        # Write sequence in 80 character lines
        for i in range(0, len(sequence), 80):
            f.write(sequence[i:i+80] + '\n')

def simple_reverse_complement(sequence: str) -> str:
    """Simple reverse complement function (inlined to avoid imports)."""
    complement = {'A': 'T', 'T': 'A', 'G': 'C', 'C': 'G'}
    return ''.join(complement.get(base, base) for base in reversed(sequence.upper()))

def detect_coding_regions(sequence: str) -> List[Tuple[int, int, int]]:
    """Auto-detect coding regions - assumes entire sequence is coding if divisible by 3."""
    if len(sequence) % 3 == 0:
        return [(0, len(sequence), 1)]
    else:
        return []

def validate_coding_regions(sequence: str, coding_regions: List[Tuple[int, int, int]]) -> Dict[str, Any]:
    """Validate coding regions and check for translation issues."""
    validation = {
        "valid_regions": [],
        "invalid_regions": [],
        "warnings": [],
        "total_regions": len(coding_regions)
    }

    for i, (start, end, strand) in enumerate(coding_regions):
        region_info = {
            "index": i,
            "start": start,
            "end": end,
            "strand": strand,
            "length": end - start,
            "valid": True,
            "warnings": []
        }

        # Check bounds
        if start < 0 or end > len(sequence) or start >= end:
            region_info["valid"] = False
            region_info["warnings"].append("Invalid coordinates")

        # Check length divisible by 3
        if region_info["length"] % 3 != 0:
            region_info["valid"] = False
            region_info["warnings"].append("Length not divisible by 3")

        if region_info["valid"]:
            try:
                # Extract sequence for this region
                if strand == 1:
                    region_seq = sequence[start:end]
                else:
                    region_seq = simple_reverse_complement(sequence[start:end])

                # Try translation
                protein = translate(region_seq)

                # Check for internal stop codons
                internal_stops = protein[:-1].count('*')
                if internal_stops > 0:
                    region_info["warnings"].append(f"Found {internal_stops} internal stop codons")

                region_info["protein_length"] = len(protein)
                validation["valid_regions"].append(region_info)

            except Exception as e:
                region_info["valid"] = False
                region_info["warnings"].append(f"Translation failed: {e}")
                validation["invalid_regions"].append(region_info)
        else:
            validation["invalid_regions"].append(region_info)

    return validation

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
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


def run_comprehensive_optimization(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    species: Optional[str] = None,
    gc_target: Optional[float] = None,
    coding_regions: Optional[List[Tuple[int, int, int]]] = None,
    protein_length: Optional[int] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Perform comprehensive DNA optimization with multiple constraints and objectives.

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        species: Target species for codon optimization
        gc_target: Target GC content (0.0-1.0)
        coding_regions: List of (start, end, strand) tuples for coding regions
        protein_length: Length for random protein generation (if no input)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Comprehensively optimized DNA sequence
            - output_file: Path to output file (if saved)
            - metadata: Optimization metadata
            - statistics: Comprehensive optimization statistics

    Example:
        >>> result = run_comprehensive_optimization("input.fasta", species="e_coli", gc_target=0.5)
        >>> print(f"Optimized for {result['metadata']['species']} with {result['statistics']['nucleotide_changes']} changes")
    """
    # Setup
    input_path = Path(input_file) if isinstance(input_file, (str, Path)) else None
    if isinstance(input_file, str) and not input_file.strip():
        raise ValueError(
            "Input is empty: provide a FASTA file path or a DNA sequence string"
        )

    config = {**DEFAULT_CONFIG, **(config or {}), **kwargs}
    # Validate merged config values (CLI and --config go through here)
    if config.get("verify_translation") is not None:
        raise ValueError(
            "Config key 'verify_translation' is not implemented by "
            "comprehensive_optimization.py: protein preservation is ALWAYS verified "
            "(gating it would let 'all_proteins_maintained' report True without "
            f"checking anything). Got {config['verify_translation']!r}."
        )
    if config.get("manufacturing_provider") is not None:
        raise ValueError(
            "Config key 'manufacturing_provider' is not implemented by "
            "comprehensive_optimization.py: the tool always applies its own "
            "built-in manufacturing constraint set (see MANUFACTURING_CONSTRAINTS). "
            f"Got {config['manufacturing_provider']!r}. Use the dedicated "
            "manufacturing_constraints.py script for per-provider constraints."
        )
    _phases = config.get("optimization_phases")
    if _phases is not None and list(_phases) != ["constraints", "objectives"]:
        raise ValueError(
            f"Config key 'optimization_phases' is fixed to ['constraints', 'objectives'] "
            f"(the implemented pipeline); got {_phases!r}"
        )
    _fmt = config.get("output_format")
    if _fmt is not None and str(_fmt).lower() != "fasta":
        raise ValueError(
            f"Config key 'output_format' must be 'fasta' (only FASTA output is "
            f"implemented; got {_fmt!r})"
        )
    for _key in ['default_protein_length', 'gc_target']:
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
    if gc_target is not None:
        config["gc_target"] = gc_target
    if protein_length is not None:
        config["default_protein_length"] = protein_length

    # Validate inputs
    if config["species"] not in config["available_species"]:
        raise ValueError(f"Species '{config['species']}' not available. Choose from: {config['available_species']}")

    if not (0 <= config["gc_target"] <= 1):
        raise ValueError("GC target must be between 0.0 and 1.0")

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

    # Determine coding regions
    if coding_regions is None:
        coding_regions = detect_coding_regions(sequence)

    # Validate coding regions
    region_validation = validate_coding_regions(sequence, coding_regions)

    if not region_validation["valid_regions"]:
        if region_validation["invalid_regions"]:
            reasons = "; ".join(
                f"{r['start']}-{r['end']}({r['strand']}): {', '.join(r.get('warnings', [])) or 'invalid'}"
                for r in region_validation["invalid_regions"]
            )
            raise ValueError(f"No valid coding regions found - {reasons}")
        else:
            print("Warning: No coding regions specified - will optimize for manufacturing only")

    # Calculate initial metrics
    initial_gc = gc_content(sequence)

    # ==========================================================================
    # PHASE 1: DEFINE CONSTRAINTS (must be satisfied)
    # ==========================================================================
    constraints = []

    # 1. Manufacturing constraints
    # Anything that could not be turned into a constraint/objective is
    # recorded here: silently dropping one would let the tool report
    # 'Optimization successful: True' while not enforcing it.
    skipped_specs = []
    manufacturing_constraints = []

    # Restriction sites
    for site in MANUFACTURING_CONSTRAINTS["restriction_sites"]:
        try:
            manufacturing_constraints.append(AvoidPattern(site))
        except Exception as exc:
            skipped_specs.append({"kind": "restriction_site", "spec": site, "error": str(exc)})
            print(f"Warning: could not add restriction-site constraint {site}: {exc}")

    # Homopolymers
    for nucleotide, max_length in MANUFACTURING_CONSTRAINTS["homopolymers"].items():
        try:
            manufacturing_constraints.append(AvoidPattern(HomopolymerPattern(nucleotide, max_length)))
        except Exception as exc:
            skipped_specs.append({"kind": "homopolymer", "spec": f"{nucleotide}>{max_length}", "error": str(exc)})
            print(f"Warning: could not add homopolymer constraint {nucleotide}>{max_length}: {exc}")

    # GC content
    gc_min, gc_max = MANUFACTURING_CONSTRAINTS["gc_global"]
    try:
        manufacturing_constraints.append(EnforceGCContent(gc_min, gc_max))
    except Exception as exc:
        skipped_specs.append({"kind": "gc_global", "spec": f"{gc_min}-{gc_max}", "error": str(exc)})
        print(f"Warning: could not add global GC constraint: {exc}")

    gc_win_min, gc_win_max, window_size = MANUFACTURING_CONSTRAINTS["gc_window"]
    try:
        manufacturing_constraints.append(EnforceGCContent(gc_win_min, gc_win_max, window=window_size))
    except Exception as exc:
        skipped_specs.append({"kind": "gc_window", "spec": f"{gc_win_min}-{gc_win_max}@{window_size}", "error": str(exc)})
        print(f"Warning: could not add window GC constraint: {exc}")

    constraints.extend(manufacturing_constraints)

    # 2. Translation constraints (maintain protein sequences)
    translation_constraints = []
    for region_info in region_validation["valid_regions"]:
        location = (region_info["start"], region_info["end"], region_info["strand"])
        try:
            translation_constraints.append(EnforceTranslation(location=location))
        except Exception as exc:
            skipped_specs.append({"kind": "translation", "spec": str(location), "error": str(exc)})
            print(f"Warning: could not add translation constraint at {location}: {exc}")

    constraints.extend(translation_constraints)

    # ==========================================================================
    # PHASE 2: DEFINE OBJECTIVES (optimization targets)
    # ==========================================================================
    objectives = []

    # 1. Codon optimization for target species
    codon_objectives = []
    for region_info in region_validation["valid_regions"]:
        location = (region_info["start"], region_info["end"], region_info["strand"])
        try:
            codon_objectives.append(CodonOptimize(species=config["species"], location=location))
        except Exception as exc:
            skipped_specs.append({"kind": "codon_objective", "spec": str(location), "error": str(exc)})
            print(f"Warning: could not add codon objective at {location}: {exc}")

    objectives.extend(codon_objectives)

    # 2. GC content optimization (as objective, not hard constraint)
    gc_objectives = []
    try:
        # Use high boost for strong preference towards target
        # target= makes EnforceGCContent an optimisation TARGET (minimise
        # |GC - target|). Passing it positionally sets mini=gc_target, i.e.
        # "GC >= target", which drifts up to the constraint ceiling.
        gc_objectives.append(
            EnforceGCContent(target=config["gc_target"], boost=1000)
        )
    except Exception as exc:
        skipped_specs.append({"kind": "gc_objective", "spec": str(config["gc_target"]), "error": str(exc)})
        print(f"Warning: could not add GC objective: {exc}")

    objectives.extend(gc_objectives)

    # ==========================================================================
    # PHASE 3: OPTIMIZATION
    # ==========================================================================
    if not constraints and not objectives:
        raise ValueError("No valid constraints or objectives could be created")

    # Create optimization problem
    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        objectives=objectives,
        logger=None
    )

    # Analyze initial state
    initial_constraint_evals = problem.constraints_evaluations()
    initial_violations = [c for c in initial_constraint_evals if not c.passes]

    # Step 1: Resolve constraints
    problem.resolve_constraints()

    constraint_evals_after_resolution = problem.constraints_evaluations()
    violations_after_resolution = [c for c in constraint_evals_after_resolution if not c.passes]

    # Step 2: Optimize objectives
    problem.optimize()

    # Get final results
    final_sequence = problem.sequence
    final_constraint_evals = problem.constraints_evaluations()
    final_violations = [c for c in final_constraint_evals if not c.passes]

    # ==========================================================================
    # PHASE 4: ANALYSIS
    # ==========================================================================

    # Overall statistics
    changes = sum(1 for a, b in zip(sequence, final_sequence) if a != b)
    final_gc = gc_content(final_sequence)

    # Verify protein sequences are maintained
    protein_verification = []
    for region_info in region_validation["valid_regions"]:
        start, end, strand = region_info["start"], region_info["end"], region_info["strand"]
        try:
            if strand == 1:
                original_cds = sequence[start:end]
                optimized_cds = final_sequence[start:end]
            else:
                original_cds = simple_reverse_complement(sequence[start:end])
                optimized_cds = simple_reverse_complement(final_sequence[start:end])

            original_protein = translate(original_cds)
            optimized_protein = translate(optimized_cds)

            # Calculate codon changes
            codon_changes = sum(1 for j in range(0, len(original_cds), 3)
                               if original_cds[j:j+3] != optimized_cds[j:j+3])
            total_codons = len(original_cds) // 3

            protein_verification.append({
                "region_index": region_info["index"],
                "start": start,
                "end": end,
                "strand": strand,
                "protein_maintained": original_protein == optimized_protein,
                "codon_changes": codon_changes,
                "total_codons": total_codons,
                "codon_change_percentage": round(100 * codon_changes / total_codons, 1) if total_codons > 0 else 0
            })

        except Exception as e:
            protein_verification.append({
                "region_index": region_info["index"],
                "start": start,
                "end": end,
                "strand": strand,
                "error": str(e)
            })

    # Compile comprehensive statistics
    statistics = {
        "sequence_length": len(sequence),
        "species": config["species"],
        "gc_target": config["gc_target"],
        "initial_gc": initial_gc,
        "final_gc": final_gc,
        "gc_change": final_gc - initial_gc,
        "nucleotide_changes": changes,
        "change_percentage": round(100 * changes / len(sequence), 2),
        "coding_regions": len(region_validation["valid_regions"]),
        "constraints_applied": len(constraints),
        "objectives_applied": len(objectives),
        "initial_violations": len(initial_violations),
        "violations_after_constraints": len(violations_after_resolution),
        "final_violations": len(final_violations),
        "skipped_specs": skipped_specs,
        "optimization_successful": len(final_violations) == 0 and not skipped_specs,
        "all_proteins_maintained": all(
            pv.get("protein_maintained", False) for pv in protein_verification
            if "error" not in pv
        ),
        "protein_verification": protein_verification,
        "phase_summary": {
            "manufacturing_constraints": len(manufacturing_constraints),
            "translation_constraints": len(translation_constraints),
            "codon_objectives": len(codon_objectives),
            "gc_objectives": len(gc_objectives)
        }
    }

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        header = f"comprehensive_{config['species']}_GC_{final_gc:.1%}_changes_{changes}"
        save_fasta(final_sequence, output_path, header)

    return {
        "result": final_sequence,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_source": input_source,
            "species": config["species"],
            "gc_target": config["gc_target"],
            "coding_regions": coding_regions,
            "config": config,
            "tool": "comprehensive_optimization"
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
    parser.add_argument('--gc-target', type=float, default=None,
                       help='Target GC content (0.0-1.0, default: 0.5)')
    parser.add_argument('--coding-start', type=int, action='append',
                       help='Start of a coding region (repeatable). GC/manufacturing constraints still apply to the WHOLE sequence; only translation is enforced per region')
    parser.add_argument('--coding-end', type=int, action='append',
                       help='End of a coding region (repeatable; must match the number of --coding-start)')
    parser.add_argument('--coding-strand', type=int, choices=[1, -1], action='append',
                       help='Strand of a coding region (1 or -1; repeatable, or give one value to apply to all regions)')
    parser.add_argument('--length', '-l', type=int,
                       default=None,
                       help='Length of random protein to generate (if no input file)')

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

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
        result = run_comprehensive_optimization(
            input_file=args.input,
            output_file=args.output,
            config=config,
            species=args.species,
            gc_target=args.gc_target,
            coding_regions=coding_regions,
            protein_length=args.length
        )

        # Print results
        stats = result['statistics']
        print("\n" + "="*60)
        print("COMPREHENSIVE OPTIMIZATION RESULTS")
        print("="*60)
        print(f"Target species: {stats['species']}")
        print(f"Sequence length: {stats['sequence_length']} bp")
        print(f"Coding regions: {stats['coding_regions']}")

        print("\nGC Content:")
        print(f"  Target: {stats['gc_target']:.1%}")
        print(f"  Initial: {stats['initial_gc']:.1%}")
        print(f"  Final: {stats['final_gc']:.1%}")
        print(f"  Change: {stats['gc_change']:+.1%}")

        print("\nSequence Changes:")
        print(f"  Nucleotide changes: {stats['nucleotide_changes']} ({stats['change_percentage']}%)")

        print("\nOptimization Summary:")
        print(f"  Constraints applied: {stats['constraints_applied']}")
        print(f"  Objectives applied: {stats['objectives_applied']}")
        print(f"  Initial violations: {stats['initial_violations']}")
        print(f"  Final violations: {stats['final_violations']}")
        print(f"  All proteins maintained: {stats['all_proteins_maintained']}")
        print(f"  Optimization successful: {stats['optimization_successful']}")

        # Protein verification details
        if stats['protein_verification']:
            print("\nProtein Verification:")
            for pv in stats['protein_verification']:
                if "error" not in pv:
                    status = "✓" if pv['protein_maintained'] else "✗"
                    print(f"  Region {pv['region_index']} ({pv['start']}-{pv['end']}): {status} " +
                          f"Codons changed: {pv['codon_changes']}/{pv['total_codons']} ({pv['codon_change_percentage']}%)")
                else:
                    print(f"  Region {pv['region_index']} ({pv['start']}-{pv['end']}): Error - {pv['error']}")

        print("\nOptimization Features Applied:")
        phase_summary = stats['phase_summary']
        print(f"  Manufacturing constraints: {phase_summary['manufacturing_constraints']}")
        print(f"  Translation constraints: {phase_summary['translation_constraints']}")
        print(f"  Codon optimization objectives: {phase_summary['codon_objectives']}")
        print(f"  GC content objectives: {phase_summary['gc_objectives']}")

        if not stats['optimization_successful']:
            print("\n❌ Optimization did not satisfy all constraints - see details above")
            sys.exit(1)

        if result['output_file']:
            print(f"\n✅ Comprehensively optimized sequence saved to: {result['output_file']}")
        else:
            print("\n✅ Comprehensive optimization completed successfully")

        return result

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()