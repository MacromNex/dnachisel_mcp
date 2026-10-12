#!/usr/bin/env python3
"""
Script: restriction_site_removal.py
Description: Remove restriction enzyme sites from DNA sequences

Original Use Case: examples/use_case_1_restriction_site_removal.py
Dependencies Removed: Simplified Bio.Restriction handling
Dependencies Minimized: Only essential dnachisel imports

Usage:
    python scripts/restriction_site_removal.py --input <input_file> --output <output_file>

Example:
    python scripts/restriction_site_removal.py --input examples/data/sample_gene.fasta --output results/no_restriction_sites.fasta
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
from pathlib import Path
from typing import Union, Optional, Dict, Any, List
import json
import sys

# Essential DNAChisel imports
from dnachisel import DnaOptimizationProblem, AvoidPattern

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "default_enzymes": [
        "BsaI", "BsmBI", "AarI", "BbsI", "BtgZI", "SapI",
        "EcoRI", "HindIII", "BamHI", "XhoI"  # Common 6bp enzymes
    ],
    "max_enzymes": 10,  # Limit for performance
    "output_format": "fasta"
}

# ==============================================================================
# Inlined Utility Functions (simplified from repo)
# ==============================================================================
def load_fasta(file_path: Path) -> str:
    """Load DNA sequence from FASTA file. Simplified from repo I/O functions."""
    try:
        with open(file_path, 'r') as f:
            content = f.read().strip()
            # Simple FASTA parser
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

def save_fasta(sequence: str, file_path: Path, header: str = "optimized_sequence") -> None:
    """Save DNA sequence to FASTA file. Simplified from repo I/O functions."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        f.write(f">{header}\n")
        # Write sequence in 80 character lines
        for i in range(0, len(sequence), 80):
            f.write(sequence[i:i+80] + '\n')

def _validate_enzyme_names(enzyme_names: List[str]) -> List[str]:
    """Ensure every name is a real Bio.Restriction enzyme.

    DNAChisel resolves '<Name>_site' through Bio.Restriction, but an unknown
    name is silently accepted as a literal pattern (which can never match DNA),
    producing a false "0 violations, success". Reject unknown names up front.
    """
    from Bio.Restriction import AllEnzymes
    known = {enzyme.__name__ for enzyme in AllEnzymes}
    unknown = [name for name in enzyme_names if name not in known]
    if unknown:
        raise ValueError(
            "Unknown restriction enzyme(s): " + ", ".join(unknown)
            + ". Use --list-enzymes or a Bio.Restriction enzyme name."
        )
    return enzyme_names

def create_enzyme_constraints(enzyme_names: List[str]) -> List[AvoidPattern]:
    """Create AvoidPattern constraints for enzyme sites.

    Each name is resolved with the '<Name>_site' DNAChisel pattern. This fails
    loudly for names that are not real enzymes instead of falling back to a
    meaningless literal pattern.
    """
    constraints = []
    for enzyme in enzyme_names:
        try:
            constraints.append(AvoidPattern(f"{enzyme}_site"))
        except Exception as e:
            raise ValueError(f"Could not create constraint for enzyme {enzyme}: {e}") from e
    return constraints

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


def _batch_output_name(input_file, used, suffix):
    """Unique output file name for a batch input (adds _2, _3 on collisions)."""
    stem = Path(input_file).stem
    count = used.get(stem, 0)
    used[stem] = count + 1
    return f"{stem}{suffix}" if count == 0 else f"{stem}_{count + 1}{suffix}"


def run_restriction_site_removal(
    input_file: Union[str, Path],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    enzyme_names: Optional[List[str]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Remove restriction enzyme sites from DNA sequences.

    Args:
        input_file: Path to input FASTA file or DNA sequence string
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        enzyme_names: List of specific enzymes to avoid
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Optimized DNA sequence
            - output_file: Path to output file (if saved)
            - metadata: Optimization metadata
            - statistics: Optimization statistics

    Example:
        >>> result = run_restriction_site_removal("input.fasta", "output.fasta")
        >>> print(result['statistics']['changed'])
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
    for _key in ['max_enzymes']:
        _val = config.get(_key)
        if _val is not None and (isinstance(_val, bool) or not isinstance(_val, (int, float))):
            raise ValueError(f"Config key '{_key}' must be a number (got {type(_val).__name__})")
    if config.get("default_enzymes") is not None and not isinstance(config["default_enzymes"], list):
        raise ValueError(f"Config key 'default_enzymes' must be a list (got {type(config['default_enzymes']).__name__})")
    if config.get("max_enzymes") is not None and config["max_enzymes"] < 1:
        raise ValueError(f"Maximum number of enzymes must be >= 1 (got {config['max_enzymes']})")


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
        # A path/sequence WAS given but cannot be resolved.
        text = str(input_file)
        if any(sep in text for sep in ("/", "\\")) or Path(text).suffix:
            raise FileNotFoundError(f"Input file not found: {input_file}")
        raise ValueError(
            "Input is neither an existing file nor a DNA sequence "
            f"(only A, T, G, C are supported): {input_file!r}"
        )
    else:
        raise FileNotFoundError(f"Input file not found: {input_file}")

    if not sequence:
        raise ValueError("Input DNA sequence is empty")

    # Determine enzymes to avoid
    if enzyme_names is None:
        enzyme_names = config["default_enzymes"][:config["max_enzymes"]]

    enzyme_names = _validate_enzyme_names(enzyme_names)

    # Create optimization constraints
    constraints = create_enzyme_constraints(enzyme_names)

    if not constraints:
        raise ValueError("No valid enzyme constraints could be created")

    # Create and solve optimization problem
    problem = DnaOptimizationProblem(
        sequence=sequence,
        constraints=constraints,
        logger=None
    )

    # Check initial constraint violations
    initial_evaluations = problem.constraints_evaluations()
    initial_violations = [c for c in initial_evaluations if not c.passes]

    # Resolve constraints
    problem.resolve_constraints()

    # Get results
    final_sequence = problem.sequence
    final_evaluations = problem.constraints_evaluations()
    final_violations = [c for c in final_evaluations if not c.passes]

    # Calculate statistics
    changes = sum(1 for a, b in zip(sequence, final_sequence) if a != b)
    statistics = {
        "sequence_length": len(sequence),
        "enzymes_targeted": len(enzyme_names),
        "constraints_created": len(constraints),
        "initial_violations": len(initial_violations),
        "final_violations": len(final_violations),
        "nucleotide_changes": changes,
        "change_percentage": round(100 * changes / len(sequence), 2),
        "optimization_successful": len(final_violations) == 0,
        "sequence_changed": sequence != final_sequence
    }

    # Save output if requested
    output_path = None
    if output_file:
        output_path = Path(output_file)
        header = f"no_restriction_sites_targeted_{len(enzyme_names)}_enzymes"
        save_fasta(final_sequence, output_path, header)

    return {
        "result": final_sequence,
        "output_file": str(output_path) if output_path else None,
        "metadata": {
            "input_source": input_source,
            "enzymes_targeted": enzyme_names,
            "config": config,
            "tool": "restriction_site_removal"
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
                       help='Input FASTA file or DNA sequence')
    parser.add_argument('--inputs',
                       help='Comma-separated input files for batch processing')
    parser.add_argument('--output', '-o',
                       help='Output FASTA file path')
    parser.add_argument('--output-dir',
                       help='Output directory for batch processing')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--enzyme', '-e', action='append',
                       help='Specific enzyme to avoid (can use multiple times)')
    parser.add_argument('--max-enzymes', type=int, default=None,
                       help='Maximum number of enzymes to target (default: 10)')
    parser.add_argument('--list-enzymes', action='store_true',
                       help='List default enzymes and exit')

    args = parser.parse_args()


    # Validate numeric options up front so that meaningless values give a clear

    # message instead of an internal numpy/range error.

    for _name in ("length", "window_size", "max_enzymes"):

        _value = getattr(args, _name, None)

        if _value is not None and _value < 1:

            print(f"Error: --{_name.replace('_', '-')} must be >= 1 (got {_value})")

            sys.exit(1)

    # List enzymes option
    if args.list_enzymes:
        print("Default enzymes targeted:")
        for enzyme in DEFAULT_CONFIG["default_enzymes"]:
            print(f"  - {enzyme}")
        return

    if not args.input and not args.inputs:
        parser.error('one of --input/-i or --inputs is required')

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

    # Override config with CLI args
    if config is None:
        config = {}
    if args.max_enzymes is not None:
        config["max_enzymes"] = args.max_enzymes

    # Batch mode: one job processes many files
    if args.inputs:
        files = [f.strip() for f in args.inputs.split(',') if f.strip()]
        out_dir = Path(args.output_dir) if args.output_dir else Path('results') / 'batch_restriction'
        failures = []
        # Disambiguate output names: two inputs may share a stem (e.g.
        # a/gene.fasta and b/gene.fasta) and must not overwrite each other.
        _used_names = {}

        for f in files:
            try:
                res = run_restriction_site_removal(
                    input_file=f,
                    output_file=out_dir / _batch_output_name(f, _used_names, "_restriction_removed.fasta"),
                    config=config,
                    enzyme_names=args.enzyme
                )
                print(f"  [{Path(f).name}] ok -> {res['output_file']}")
            except Exception as e:
                failures.append((f, str(e)))
                print(f"  [{Path(f).name}] FAILED: {e}")
        print(f"\nBatch complete: {len(files) - len(failures)}/{len(files)} succeeded")
        if failures:
            print(f"❌ {len(failures)} of {len(files)} file(s) failed")
            sys.exit(1)
        return

    # Run optimization
    try:
        result = run_restriction_site_removal(
            input_file=args.input,
            output_file=args.output,
            config=config,
            enzyme_names=args.enzyme
        )

        # Print results
        stats = result['statistics']
        print("\n" + "="*50)
        print("RESTRICTION SITE REMOVAL RESULTS")
        print("="*50)
        print(f"Input sequence length: {stats['sequence_length']} bp")
        print(f"Enzymes targeted: {stats['enzymes_targeted']}")
        print(f"Constraints created: {stats['constraints_created']}")
        print(f"Initial violations: {stats['initial_violations']}")
        print(f"Final violations: {stats['final_violations']}")
        print(f"Nucleotide changes: {stats['nucleotide_changes']} ({stats['change_percentage']}%)")
        print(f"Optimization successful: {stats['optimization_successful']}")
        print(f"Sequence changed: {stats['sequence_changed']}")

        if not stats['optimization_successful']:
            print("\n❌ Optimization did not satisfy all constraints - see details above")
            sys.exit(1)

        if result['output_file']:
            print(f"\n✅ Optimized sequence saved to: {result['output_file']}")
        else:
            print("\n✅ Optimization completed successfully")
            print("First 100 characters of optimized sequence:")
            print(result['result'][:100])

        return result

    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()